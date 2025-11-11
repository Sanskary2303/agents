"""
LiveKit Voice Agent with Intelligent Interruption Handling
Main agent implementation integrating the interruption handler
"""

import asyncio
from typing import Optional
from livekit import agents, rtc
from livekit.agents import (
    AutoSubscribe,
    JobContext,
    WorkerOptions,
    cli,
)
from livekit.agents.llm import ChatContext, ChatMessage
from livekit.agents.voice_assistant import VoiceAssistant
from livekit.plugins import silero

# Import AI providers based on configuration
try:
    from livekit.plugins import openai
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

try:
    from livekit.plugins import google
    HAS_GOOGLE = True
except ImportError:
    HAS_GOOGLE = False

from interruption_handler import InterruptionHandler, AgentState
from config import config
from logger import get_logger


logger = get_logger("VoiceAgent")


class InterruptibleVoiceAssistant:
    """
    Voice assistant with intelligent interruption handling.
    Wraps LiveKit's VoiceAssistant with custom interruption logic.
    """
    
    def __init__(self, ctx: JobContext):
        """
        Initialize the interruptible voice assistant
        
        Args:
            ctx: LiveKit job context
        """
        self.ctx = ctx
        self.assistant: Optional[VoiceAssistant] = None
        self.interruption_handler = InterruptionHandler(
            on_valid_interruption=self._on_valid_interruption,
            on_filler_detected=self._on_filler_detected
        )
        
        # Chat context for conversation
        self.chat_ctx = ChatContext(
            messages=[
                ChatMessage(
                    role="system",
                    content=(
                        "You are a helpful voice assistant. "
                        "Keep your responses concise and natural. "
                        "You can be interrupted by the user at any time."
                    )
                )
            ]
        )
        
        logger.info("InterruptibleVoiceAssistant initialized")
    
    async def start(self):
        """Start the voice assistant"""
        logger.info("Starting voice assistant...")
        logger.info(f"AI Provider: {config.AI_PROVIDER}")
        
        # Select AI provider based on configuration
        if config.AI_PROVIDER == "gemini":
            if not HAS_GOOGLE:
                raise ImportError(
                    "Google/Gemini plugin not installed. "
                    "Run: pip install livekit-plugins-google"
                )
            
            logger.info("Using Google Gemini for STT/LLM/TTS")
            # Initialize the voice assistant with Google
            self.assistant = VoiceAssistant(
                vad=silero.VAD.load(),
                stt=google.STT(),
                llm=google.LLM(model="gemini-1.5-flash"),
                tts=google.TTS(),
                chat_ctx=self.chat_ctx,
            )
        
        elif config.AI_PROVIDER == "openai":
            if not HAS_OPENAI:
                raise ImportError(
                    "OpenAI plugin not installed. "
                    "Run: pip install livekit-plugins-openai"
                )
            
            logger.info("Using OpenAI for STT/LLM/TTS")
            # Initialize the voice assistant with OpenAI
            self.assistant = VoiceAssistant(
                vad=silero.VAD.load(),
                stt=openai.STT(),
                llm=openai.LLM(model="gpt-4"),
                tts=openai.TTS(),
                chat_ctx=self.chat_ctx,
            )
        
        else:
            raise ValueError(
                f"Unknown AI provider: {config.AI_PROVIDER}. "
                "Must be 'gemini' or 'openai'"
            )
        
        # Set up event handlers
        self._setup_event_handlers()
        
        # Start the assistant
        self.assistant.start(self.ctx.room)
        
        logger.info("Voice assistant started successfully")
    
    def _setup_event_handlers(self):
        """Set up event handlers for the voice assistant"""
        if not self.assistant:
            return
        
        # Handle agent speaking state
        @self.assistant.on("agent_started_speaking")
        def on_agent_started_speaking():
            logger.debug("Agent started speaking")
            asyncio.create_task(
                self.interruption_handler.set_agent_speaking(True)
            )
        
        @self.assistant.on("agent_stopped_speaking")
        def on_agent_stopped_speaking():
            logger.debug("Agent stopped speaking")
            asyncio.create_task(
                self.interruption_handler.set_agent_speaking(False)
            )
        
        # Handle user speech with interruption logic
        @self.assistant.on("user_speech_committed")
        def on_user_speech_committed(message: str):
            logger.info(f"User speech committed: {message}")
            asyncio.create_task(
                self._handle_user_speech(message)
            )
        
        # Handle interim transcriptions
        @self.assistant.on("interim_transcript")
        def on_interim_transcript(transcript: str, confidence: float):
            logger.debug(f"Interim transcript: {transcript} (confidence: {confidence:.2f})")
            asyncio.create_task(
                self._handle_interim_transcript(transcript, confidence)
            )
    
    async def _handle_user_speech(self, message: str):
        """
        Handle committed user speech
        
        Args:
            message: Final transcribed message
        """
        # Process through interruption handler
        should_process = await self.interruption_handler.process_speech_event(
            text=message,
            confidence=1.0,  # Final transcripts have high confidence
            is_final=True
        )
        
        if not should_process:
            logger.info(f"Ignoring filler speech: '{message}'")
            return
        
        logger.info(f"Processing user message: '{message}'")
    
    async def _handle_interim_transcript(self, transcript: str, confidence: float):
        """
        Handle interim transcriptions for early interruption detection
        
        Args:
            transcript: Interim transcript
            confidence: Confidence score
        """
        # Only process if agent is speaking
        if not self.interruption_handler.is_agent_speaking():
            return
        
        # Check if this should interrupt
        should_interrupt = await self.interruption_handler.process_speech_event(
            text=transcript,
            confidence=confidence,
            is_final=False
        )
        
        if should_interrupt and self.assistant:
            logger.warning(f"Interrupting agent due to: '{transcript}'")
            # Cancel current agent speech
            # Note: Actual implementation depends on LiveKit SDK version
            # This is a placeholder for the interruption mechanism
            try:
                if hasattr(self.assistant, 'cancel_speech'):
                    await self.assistant.cancel_speech()
            except Exception as e:
                logger.error(f"Error canceling speech: {e}")
    
    async def _on_valid_interruption(
        self,
        text: str,
        confidence: float,
        meaningful_content: str
    ):
        """
        Callback for valid interruptions
        
        Args:
            text: Original text
            confidence: Confidence score
            meaningful_content: Extracted meaningful content
        """
        logger.warning(
            f"Valid interruption detected: '{text}' -> '{meaningful_content}'"
        )
        
        # Stop the agent's current speech
        if self.assistant:
            try:
                # Attempt to cancel ongoing speech
                # Implementation depends on LiveKit SDK capabilities
                if hasattr(self.assistant, 'cancel_speech'):
                    await self.assistant.cancel_speech()
                    logger.info("Agent speech canceled")
            except Exception as e:
                logger.error(f"Error handling interruption: {e}")
    
    async def _on_filler_detected(
        self,
        text: str,
        confidence: float,
        reason: str
    ):
        """
        Callback for detected fillers
        
        Args:
            text: Filler text
            confidence: Confidence score
            reason: Reason for classification as filler
        """
        logger.debug(f"Filler detected and ignored: '{text}' - {reason}")
    
    def get_stats(self) -> dict:
        """Get assistant statistics"""
        return self.interruption_handler.get_stats()


async def entrypoint(ctx: JobContext):
    """
    Main entry point for the LiveKit agent
    
    Args:
        ctx: LiveKit job context
    """
    logger.info(f"Connecting to room: {ctx.room.name}")
    
    # Wait for participant to connect
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
    
    # Create and start the interruptible assistant
    assistant = InterruptibleVoiceAssistant(ctx)
    await assistant.start()
    
    logger.info("Agent is ready and listening...")
    
    # Log statistics periodically
    async def log_stats():
        while True:
            await asyncio.sleep(60)  # Every minute
            stats = assistant.get_stats()
            logger.info(f"Statistics: {stats}")
    
    # Start stats logging task
    asyncio.create_task(log_stats())


if __name__ == "__main__":
    # Validate configuration before starting
    try:
        config.validate()
        logger.info("Configuration validated successfully")
        logger.info(f"LiveKit URL: {config.LIVEKIT_URL}")
        logger.info(f"Filler filtering: {'Enabled' if config.ENABLE_FILLER_FILTERING else 'Disabled'}")
        logger.info(f"Ignored words: {config.get_ignored_words()}")
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        exit(1)
    
    # Run the agent
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
        )
    )
