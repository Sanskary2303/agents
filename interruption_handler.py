"""
Interruption Handler Module
Core logic for handling voice interruptions in LiveKit agent
Extends LiveKit's VAD without modifying the base SDK
"""

import asyncio
import time
from typing import Optional, Callable
from datetime import datetime, timedelta
from enum import Enum

from filler_detector import FillerDetector, SpeechSegment
from logger import interrupt_logger, get_logger
from config import config


class AgentState(Enum):
    """Agent speaking states"""
    IDLE = "idle"
    SPEAKING = "speaking"
    LISTENING = "listening"
    INTERRUPTED = "interrupted"


class InterruptionHandler:
    """
    Handles intelligent interruption detection for LiveKit agents.
    
    Key features:
    - Filters filler words when agent is speaking
    - Allows all speech when agent is idle
    - Detects genuine interruptions with keywords
    - Maintains real-time responsiveness
    - Thread-safe and async-compatible
    """
    
    def __init__(
        self,
        on_valid_interruption: Optional[Callable] = None,
        on_filler_detected: Optional[Callable] = None
    ):
        """
        Initialize the interruption handler
        
        Args:
            on_valid_interruption: Callback for valid interruptions
            on_filler_detected: Callback for detected fillers
        """
        self.filler_detector = FillerDetector()
        self.logger = get_logger("InterruptionHandler")
        
        # State tracking
        self._agent_state = AgentState.IDLE
        self._state_lock = asyncio.Lock()
        self._last_speech_time: Optional[datetime] = None
        self._current_utterance_start: Optional[datetime] = None
        
        # Callbacks
        self._on_valid_interruption = on_valid_interruption
        self._on_filler_detected = on_filler_detected
        
        # Statistics
        self._total_interruptions = 0
        self._total_fillers = 0
        
        self.logger.info("InterruptionHandler initialized")
        self.logger.info(f"Ignored filler words: {config.get_ignored_words()}")
    
    async def set_agent_speaking(self, is_speaking: bool):
        """
        Update agent speaking state
        
        Args:
            is_speaking: True if agent is currently speaking
        """
        async with self._state_lock:
            old_state = self._agent_state
            
            if is_speaking:
                self._agent_state = AgentState.SPEAKING
                self.logger.debug("Agent state: SPEAKING")
            else:
                self._agent_state = AgentState.IDLE
                self.logger.debug("Agent state: IDLE")
            
            if old_state != self._agent_state:
                self.logger.info(f"Agent state changed: {old_state.value} -> {self._agent_state.value}")
    
    def is_agent_speaking(self) -> bool:
        """Check if agent is currently speaking"""
        return self._agent_state == AgentState.SPEAKING
    
    async def process_speech_event(
        self,
        text: str,
        confidence: float = 1.0,
        is_final: bool = True
    ) -> bool:
        """
        Process incoming speech and determine if it should interrupt the agent
        
        Args:
            text: Transcribed text from user
            confidence: ASR confidence score (0.0 to 1.0)
            is_final: Whether this is a final transcription
            
        Returns:
            True if this should interrupt the agent, False otherwise
        """
        if not text or not text.strip():
            return False
        
        # Record timing
        self._last_speech_time = datetime.now()
        
        if self._current_utterance_start is None:
            self._current_utterance_start = datetime.now()
        
        agent_speaking = self.is_agent_speaking()
        
        # If agent is not speaking, all speech is valid
        if not agent_speaking:
            interrupt_logger.log_speech_registered(text, confidence, agent_speaking)
            self._current_utterance_start = None
            return True
        
        # If filler filtering is disabled, allow all interruptions
        if not config.ENABLE_FILLER_FILTERING:
            return True
        
        # Check if this is filler-only speech
        is_filler, reason = self.filler_detector.is_filler_only(text, confidence)
        
        if is_filler:
            # Check duration - long fillers might be hesitation before real speech
            if self._current_utterance_start:
                duration_ms = (datetime.now() - self._current_utterance_start).total_seconds() * 1000
                if duration_ms > config.MAX_FILLER_DURATION_MS:
                    # Treat as potential real speech if filler is too long
                    self.logger.warning(
                        f"Filler duration ({duration_ms:.0f}ms) exceeds threshold, "
                        "treating as valid speech"
                    )
                    is_filler = False
        
        if is_filler:
            # This is a filler - ignore it
            self._total_fillers += 1
            interrupt_logger.log_filler_ignored(text, confidence, reason, agent_speaking)
            
            # Call filler callback if provided
            if self._on_filler_detected:
                try:
                    if asyncio.iscoroutinefunction(self._on_filler_detected):
                        await self._on_filler_detected(text, confidence, reason)
                    else:
                        self._on_filler_detected(text, confidence, reason)
                except Exception as e:
                    self.logger.error(f"Error in filler callback: {e}")
            
            return False
        else:
            # This is meaningful speech - interrupt the agent
            self._total_interruptions += 1
            
            # Check for explicit interruption keywords
            has_keywords = self.filler_detector.contains_interruption_keywords(text)
            meaningful_content = self.filler_detector.extract_meaningful_content(text)
            
            interrupt_logger.log_valid_interruption(
                text,
                confidence,
                agent_speaking,
                f"Contains: '{meaningful_content}'" + 
                (" [INTERRUPT KEYWORD]" if has_keywords else "")
            )
            
            # Call interruption callback if provided
            if self._on_valid_interruption:
                try:
                    if asyncio.iscoroutinefunction(self._on_valid_interruption):
                        await self._on_valid_interruption(text, confidence, meaningful_content)
                    else:
                        self._on_valid_interruption(text, confidence, meaningful_content)
                except Exception as e:
                    self.logger.error(f"Error in interruption callback: {e}")
            
            # Reset utterance tracking
            self._current_utterance_start = None
            
            return True
    
    async def handle_transcription_event(self, event: dict) -> bool:
        """
        Handle transcription events from LiveKit
        
        Args:
            event: Transcription event dictionary with 'text', 'confidence', 'is_final'
            
        Returns:
            True if should interrupt, False otherwise
        """
        text = event.get('text', '')
        confidence = event.get('confidence', 1.0)
        is_final = event.get('is_final', True)
        
        return await self.process_speech_event(text, confidence, is_final)
    
    def update_ignored_words(self, words: set):
        """
        Dynamically update the list of ignored filler words
        
        Args:
            words: Set of words to ignore
        """
        self.filler_detector.update_ignored_words(words)
        config.update_ignored_words(list(words))
        self.logger.info(f"Updated ignored words: {words}")
    
    def add_ignored_word(self, word: str):
        """Add a word to the ignored list at runtime"""
        self.filler_detector.add_ignored_word(word)
        config.add_ignored_word(word)
        self.logger.info(f"Added ignored word: '{word}'")
    
    def remove_ignored_word(self, word: str):
        """Remove a word from the ignored list at runtime"""
        self.filler_detector.remove_ignored_word(word)
        config.remove_ignored_word(word)
        self.logger.info(f"Removed ignored word: '{word}'")
    
    def get_stats(self) -> dict:
        """Get handler statistics"""
        return {
            'agent_state': self._agent_state.value,
            'total_interruptions': self._total_interruptions,
            'total_fillers_ignored': self._total_fillers,
            'ignored_words_count': len(self.filler_detector.ignored_words),
            'last_speech_time': self._last_speech_time.isoformat() if self._last_speech_time else None,
            'logger_stats': interrupt_logger.get_stats()
        }
    
    def reset_stats(self):
        """Reset all statistics"""
        self._total_interruptions = 0
        self._total_fillers = 0
        interrupt_logger.reset_stats()
        self.logger.info("Statistics reset")
