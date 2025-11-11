"""
Configuration module for LiveKit Voice Interruption Handler
Loads environment variables and provides centralized configuration access
"""

import os
from typing import List, Set
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Central configuration class for the LiveKit agent"""
    
    # LiveKit Server Settings
    LIVEKIT_URL: str = os.getenv("LIVEKIT_URL", "wss://localhost:7880")
    LIVEKIT_API_KEY: str = os.getenv("LIVEKIT_API_KEY", "")
    LIVEKIT_API_SECRET: str = os.getenv("LIVEKIT_API_SECRET", "")
    
    # AI Provider Selection
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "gemini")  # "gemini" or "openai"
    
    # Google Gemini Settings
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    
    # OpenAI Settings (optional)
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    
    # Interruption Handler Settings
    _IGNORED_FILLER_WORDS_RAW: str = os.getenv(
        "IGNORED_FILLER_WORDS",
        "uh,umm,hmm,haan,er,ah,like,you know,yeah,okay,oh"
    )
    
    IGNORED_FILLER_WORDS: Set[str] = set(
        word.strip().lower() 
        for word in _IGNORED_FILLER_WORDS_RAW.split(",")
        if word.strip()
    )
    
    # ASR Confidence threshold (0.0 to 1.0)
    ASR_CONFIDENCE_THRESHOLD: float = float(
        os.getenv("ASR_CONFIDENCE_THRESHOLD", "0.6")
    )
    
    # Feature flags
    ENABLE_FILLER_FILTERING: bool = os.getenv(
        "ENABLE_FILLER_FILTERING", "true"
    ).lower() == "true"
    
    ENABLE_INTERRUPT_LOGGING: bool = os.getenv(
        "ENABLE_INTERRUPT_LOGGING", "true"
    ).lower() == "true"
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()
    
    # Timing settings (in milliseconds)
    MAX_FILLER_DURATION_MS: int = int(
        os.getenv("MAX_FILLER_DURATION_MS", "1500")
    )
    
    INTERRUPT_GRACE_PERIOD_MS: int = int(
        os.getenv("INTERRUPT_GRACE_PERIOD_MS", "200")
    )
    
    @classmethod
    def add_ignored_word(cls, word: str) -> None:
        """Dynamically add a word to the ignored filler words set"""
        cls.IGNORED_FILLER_WORDS.add(word.strip().lower())
    
    @classmethod
    def remove_ignored_word(cls, word: str) -> None:
        """Dynamically remove a word from the ignored filler words set"""
        cls.IGNORED_FILLER_WORDS.discard(word.strip().lower())
    
    @classmethod
    def update_ignored_words(cls, words: List[str]) -> None:
        """Replace the entire ignored words list"""
        cls.IGNORED_FILLER_WORDS = set(
            word.strip().lower() for word in words if word.strip()
        )
    
    @classmethod
    def get_ignored_words(cls) -> Set[str]:
        """Get current set of ignored filler words"""
        return cls.IGNORED_FILLER_WORDS.copy()
    
    @classmethod
    def validate(cls) -> bool:
        """Validate required configuration"""
        required = [
            ("LIVEKIT_URL", cls.LIVEKIT_URL),
            ("LIVEKIT_API_KEY", cls.LIVEKIT_API_KEY),
            ("LIVEKIT_API_SECRET", cls.LIVEKIT_API_SECRET),
        ]
        
        # Check AI provider specific requirements
        if cls.AI_PROVIDER == "gemini":
            required.append(("GOOGLE_API_KEY", cls.GOOGLE_API_KEY))
        elif cls.AI_PROVIDER == "openai":
            required.append(("OPENAI_API_KEY", cls.OPENAI_API_KEY))
        
        missing = [name for name, value in required if not value]
        
        if missing:
            raise ValueError(
                f"Missing required configuration: {', '.join(missing)}\n"
                f"AI Provider: {cls.AI_PROVIDER}\n"
                "Please check your .env file"
            )
        
        return True


# Export singleton instance
config = Config()
