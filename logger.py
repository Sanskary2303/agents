"""
Logging utilities for the LiveKit Voice Interruption Handler
Provides structured logging with colors and filtering capabilities
"""

import logging
import sys
from datetime import datetime
from typing import Optional

try:
    import colorlog
    HAS_COLORLOG = True
except ImportError:
    HAS_COLORLOG = False

from config import config


class InterruptionLogger:
    """
    Specialized logger for tracking interruption events
    Provides separate logging for ignored vs valid interruptions
    """
    
    def __init__(self, name: str = "InterruptionHandler"):
        self.logger = self._setup_logger(name)
        self.interrupt_count = 0
        self.filler_count = 0
        
    def _setup_logger(self, name: str) -> logging.Logger:
        """Set up a logger with appropriate formatting"""
        logger = logging.getLogger(name)
        logger.setLevel(getattr(logging, config.LOG_LEVEL))
        
        # Clear any existing handlers
        logger.handlers.clear()
        
        # Create console handler
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(getattr(logging, config.LOG_LEVEL))
        
        # Create formatter
        if HAS_COLORLOG:
            formatter = colorlog.ColoredFormatter(
                '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S',
                log_colors={
                    'DEBUG': 'cyan',
                    'INFO': 'green',
                    'WARNING': 'yellow',
                    'ERROR': 'red',
                    'CRITICAL': 'red,bg_white',
                }
            )
        else:
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
        
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger
    
    def log_filler_ignored(
        self,
        text: str,
        confidence: float,
        reason: str,
        agent_speaking: bool
    ):
        """Log when a filler is detected and ignored"""
        if not config.ENABLE_INTERRUPT_LOGGING:
            return
        
        self.filler_count += 1
        
        self.logger.info(
            f"[FILLER IGNORED] #{self.filler_count} | "
            f"Text: '{text}' | "
            f"Confidence: {confidence:.2f} | "
            f"Agent Speaking: {agent_speaking} | "
            f"Reason: {reason}"
        )
    
    def log_valid_interruption(
        self,
        text: str,
        confidence: float,
        agent_speaking: bool,
        action_taken: str = "Agent stopped"
    ):
        """Log when a valid interruption is detected"""
        if not config.ENABLE_INTERRUPT_LOGGING:
            return
        
        self.interrupt_count += 1
        
        self.logger.warning(
            f"[VALID INTERRUPT] #{self.interrupt_count} | "
            f"Text: '{text}' | "
            f"Confidence: {confidence:.2f} | "
            f"Agent Speaking: {agent_speaking} | "
            f"Action: {action_taken}"
        )
    
    def log_speech_registered(
        self,
        text: str,
        confidence: float,
        agent_speaking: bool
    ):
        """Log when speech is registered (agent not speaking)"""
        if not config.ENABLE_INTERRUPT_LOGGING:
            return
        
        self.logger.info(
            f"[SPEECH REGISTERED] Text: '{text}' | "
            f"Confidence: {confidence:.2f} | "
            f"Agent Speaking: {agent_speaking}"
        )
    
    def log_event(
        self,
        event_type: str,
        message: str,
        level: str = "INFO"
    ):
        """Log a general event"""
        log_func = getattr(self.logger, level.lower(), self.logger.info)
        log_func(f"[{event_type}] {message}")
    
    def get_stats(self) -> dict:
        """Get statistics about logged events"""
        return {
            'total_interruptions': self.interrupt_count,
            'total_fillers_ignored': self.filler_count,
            'timestamp': datetime.now().isoformat()
        }
    
    def reset_stats(self):
        """Reset event counters"""
        self.interrupt_count = 0
        self.filler_count = 0


# Create global logger instance
interrupt_logger = InterruptionLogger()


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Get a configured logger instance
    
    Args:
        name: Optional logger name
        
    Returns:
        Configured logger
    """
    logger_name = name or "LiveKitAgent"
    logger = logging.getLogger(logger_name)
    
    if not logger.handlers:
        logger.setLevel(getattr(logging, config.LOG_LEVEL))
        handler = logging.StreamHandler(sys.stdout)
        
        if HAS_COLORLOG:
            formatter = colorlog.ColoredFormatter(
                '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S',
                log_colors={
                    'DEBUG': 'cyan',
                    'INFO': 'green',
                    'WARNING': 'yellow',
                    'ERROR': 'red',
                    'CRITICAL': 'red,bg_white',
                }
            )
        else:
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
        
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    return logger
