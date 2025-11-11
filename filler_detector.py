"""
Filler Word Detection Module
Handles detection and classification of filler words vs meaningful speech
"""

import re
from typing import Set, Tuple, List, Optional
from dataclasses import dataclass
from datetime import datetime

from config import config


@dataclass
class SpeechSegment:
    """Represents a segment of transcribed speech"""
    text: str
    confidence: float
    timestamp: datetime
    is_final: bool = True
    
    
class FillerDetector:
    """
    Detects and classifies speech segments as filler-only or meaningful.
    Thread-safe and designed for real-time processing.
    """
    
    def __init__(self, ignored_words: Optional[Set[str]] = None):
        """
        Initialize the filler detector
        
        Args:
            ignored_words: Set of words to treat as fillers. 
                          If None, uses config default.
        """
        self.ignored_words = ignored_words or config.get_ignored_words()
        self._ignored_pattern = self._build_pattern()
    
    def _build_pattern(self) -> re.Pattern:
        """
        Build regex pattern for efficient filler detection.
        Matches whole words only, case-insensitive.
        """
        # Escape special regex characters and create word boundary pattern
        escaped_words = [re.escape(word) for word in self.ignored_words]
        pattern = r'\b(' + '|'.join(escaped_words) + r')\b'
        return re.compile(pattern, re.IGNORECASE)
    
    def is_filler_only(self, text: str, confidence: float = 1.0) -> Tuple[bool, str]:
        """
        Determine if the text contains only filler words
        
        Args:
            text: Transcribed text to analyze
            confidence: ASR confidence score (0.0 to 1.0)
        
        Returns:
            Tuple of (is_filler_only: bool, reason: str)
        """
        if not text or not text.strip():
            return True, "Empty text"
        
        # Check confidence threshold
        if confidence < config.ASR_CONFIDENCE_THRESHOLD:
            return True, f"Low confidence: {confidence:.2f}"
        
        # Normalize text: lowercase, remove extra whitespace and punctuation
        normalized = self._normalize_text(text)
        
        if not normalized:
            return True, "No meaningful content after normalization"
        
        # Remove all filler words
        without_fillers = self._ignored_pattern.sub('', normalized)
        without_fillers = ' '.join(without_fillers.split())  # Clean up whitespace
        
        # If nothing remains, it was all fillers
        is_filler = len(without_fillers.strip()) == 0
        
        if is_filler:
            return True, f"Only filler words: '{text}'"
        else:
            return False, f"Contains meaningful content: '{without_fillers}'"
    
    def extract_meaningful_content(self, text: str) -> str:
        """
        Extract non-filler content from text
        
        Args:
            text: Input text
            
        Returns:
            Text with filler words removed
        """
        normalized = self._normalize_text(text)
        without_fillers = self._ignored_pattern.sub('', normalized)
        return ' '.join(without_fillers.split())
    
    def contains_interruption_keywords(self, text: str) -> bool:
        """
        Check if text contains common interruption keywords
        
        Args:
            text: Input text
            
        Returns:
            True if interruption keywords found
        """
        interruption_keywords = {
            'wait', 'stop', 'hold', 'pause', 'no', 'wrong',
            'actually', 'instead', 'cancel', 'nevermind'
        }
        
        normalized = self._normalize_text(text)
        words = normalized.split()
        
        return any(word in interruption_keywords for word in words)
    
    def _normalize_text(self, text: str) -> str:
        """
        Normalize text for comparison
        
        Args:
            text: Input text
            
        Returns:
            Normalized lowercase text with cleaned punctuation
        """
        # Convert to lowercase
        text = text.lower()
        
        # Remove punctuation but keep spaces
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # Normalize whitespace
        text = ' '.join(text.split())
        
        return text
    
    def update_ignored_words(self, words: Set[str]) -> None:
        """
        Dynamically update the set of ignored filler words
        
        Args:
            words: New set of words to ignore
        """
        self.ignored_words = words
        self._ignored_pattern = self._build_pattern()
    
    def add_ignored_word(self, word: str) -> None:
        """Add a single word to ignored set"""
        self.ignored_words.add(word.lower().strip())
        self._ignored_pattern = self._build_pattern()
    
    def remove_ignored_word(self, word: str) -> None:
        """Remove a single word from ignored set"""
        self.ignored_words.discard(word.lower().strip())
        self._ignored_pattern = self._build_pattern()


class FillerAnalyzer:
    """
    Analyzes patterns in filler word usage over time.
    Useful for debugging and optimization.
    """
    
    def __init__(self):
        self.filler_events: List[dict] = []
        self.valid_events: List[dict] = []
    
    def record_filler(self, text: str, confidence: float, reason: str):
        """Record a filler event"""
        self.filler_events.append({
            'timestamp': datetime.now(),
            'text': text,
            'confidence': confidence,
            'reason': reason
        })
    
    def record_valid(self, text: str, confidence: float):
        """Record a valid speech event"""
        self.valid_events.append({
            'timestamp': datetime.now(),
            'text': text,
            'confidence': confidence
        })
    
    def get_stats(self) -> dict:
        """Get statistics about filler detection"""
        total = len(self.filler_events) + len(self.valid_events)
        
        return {
            'total_events': total,
            'filler_events': len(self.filler_events),
            'valid_events': len(self.valid_events),
            'filler_ratio': len(self.filler_events) / total if total > 0 else 0,
            'recent_fillers': self.filler_events[-10:],
            'recent_valid': self.valid_events[-10:]
        }
    
    def clear_stats(self):
        """Clear all recorded events"""
        self.filler_events.clear()
        self.valid_events.clear()
