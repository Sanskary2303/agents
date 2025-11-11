"""
Unit tests for InterruptionHandler module
"""

import pytest
import asyncio
from interruption_handler import InterruptionHandler, AgentState


class TestInterruptionHandler:
    """Test suite for interruption handling logic"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.handler = InterruptionHandler()
        self.interruption_log = []
        self.filler_log = []
        
        # Set up callbacks
        async def on_interrupt(text, confidence, meaningful):
            self.interruption_log.append({
                'text': text,
                'confidence': confidence,
                'meaningful': meaningful
            })
        
        async def on_filler(text, confidence, reason):
            self.filler_log.append({
                'text': text,
                'confidence': confidence,
                'reason': reason
            })
        
        self.handler._on_valid_interruption = on_interrupt
        self.handler._on_filler_detected = on_filler
    
    @pytest.mark.asyncio
    async def test_agent_state_tracking(self):
        """Test agent speaking state management"""
        # Initially idle
        assert not self.handler.is_agent_speaking()
        
        # Set to speaking
        await self.handler.set_agent_speaking(True)
        assert self.handler.is_agent_speaking()
        
        # Back to idle
        await self.handler.set_agent_speaking(False)
        assert not self.handler.is_agent_speaking()
    
    @pytest.mark.asyncio
    async def test_filler_ignored_when_agent_speaking(self):
        """Test that fillers are ignored when agent is speaking"""
        await self.handler.set_agent_speaking(True)
        
        # Process filler speech
        should_interrupt = await self.handler.process_speech_event(
            text="umm",
            confidence=0.95,
            is_final=True
        )
        
        # Should not interrupt
        assert not should_interrupt
        
        # Should log as filler
        assert len(self.filler_log) == 1
        assert self.filler_log[0]['text'] == "umm"
    
    @pytest.mark.asyncio
    async def test_valid_interruption_when_agent_speaking(self):
        """Test that meaningful speech interrupts when agent is speaking"""
        await self.handler.set_agent_speaking(True)
        
        # Process meaningful speech
        should_interrupt = await self.handler.process_speech_event(
            text="wait one second",
            confidence=0.95,
            is_final=True
        )
        
        # Should interrupt
        assert should_interrupt
        
        # Should log as valid interruption
        assert len(self.interruption_log) == 1
        assert "wait" in self.interruption_log[0]['meaningful']
    
    @pytest.mark.asyncio
    async def test_all_speech_registered_when_agent_idle(self):
        """Test that all speech is registered when agent is idle"""
        await self.handler.set_agent_speaking(False)
        
        # Even fillers should be registered
        should_register = await self.handler.process_speech_event(
            text="umm",
            confidence=0.95,
            is_final=True
        )
        
        # Should register
        assert should_register
        
        # Should not be in filler log (not ignored)
        assert len(self.filler_log) == 0
    
    @pytest.mark.asyncio
    async def test_mixed_filler_and_command(self):
        """Test handling of mixed filler and command"""
        await self.handler.set_agent_speaking(True)
        
        # "umm okay stop" should interrupt
        should_interrupt = await self.handler.process_speech_event(
            text="umm okay stop",
            confidence=0.95,
            is_final=True
        )
        
        assert should_interrupt
        assert len(self.interruption_log) == 1
    
    @pytest.mark.asyncio
    async def test_low_confidence_filtered(self):
        """Test that low confidence speech is filtered"""
        await self.handler.set_agent_speaking(True)
        
        # Low confidence meaningful speech
        should_interrupt = await self.handler.process_speech_event(
            text="hello there",
            confidence=0.3,  # Below default threshold of 0.6
            is_final=True
        )
        
        # Should be filtered as filler
        assert not should_interrupt
        assert len(self.filler_log) == 1
    
    @pytest.mark.asyncio
    async def test_interruption_keywords_detected(self):
        """Test detection of interruption keywords"""
        await self.handler.set_agent_speaking(True)
        
        keywords = ["wait", "stop", "no", "hold on"]
        
        for keyword in keywords:
            self.interruption_log.clear()
            
            should_interrupt = await self.handler.process_speech_event(
                text=keyword,
                confidence=0.95,
                is_final=True
            )
            
            assert should_interrupt, f"'{keyword}' should trigger interruption"
            assert len(self.interruption_log) == 1
    
    @pytest.mark.asyncio
    async def test_dynamic_word_updates(self):
        """Test dynamic updating of ignored words at runtime"""
        await self.handler.set_agent_speaking(True)
        
        # 'okay' should initially be meaningful
        should_interrupt = await self.handler.process_speech_event(
            text="okay",
            confidence=0.95,
            is_final=True
        )
        assert should_interrupt
        
        # Add 'okay' to ignored list
        self.handler.add_ignored_word("okay")
        
        self.interruption_log.clear()
        self.filler_log.clear()
        
        # Now 'okay' should be ignored
        should_interrupt = await self.handler.process_speech_event(
            text="okay",
            confidence=0.95,
            is_final=True
        )
        assert not should_interrupt
        assert len(self.filler_log) == 1
    
    @pytest.mark.asyncio
    async def test_empty_text_handling(self):
        """Test handling of empty or whitespace-only text"""
        await self.handler.set_agent_speaking(True)
        
        test_cases = ["", "   ", "\n"]
        
        for text in test_cases:
            should_interrupt = await self.handler.process_speech_event(
                text=text,
                confidence=0.95,
                is_final=True
            )
            
            # Empty text should not interrupt
            assert not should_interrupt
    
    @pytest.mark.asyncio
    async def test_statistics_tracking(self):
        """Test statistics collection"""
        await self.handler.set_agent_speaking(True)
        
        # Generate some events
        await self.handler.process_speech_event("umm", 0.95, True)  # Filler
        await self.handler.process_speech_event("wait", 0.95, True)  # Interrupt
        await self.handler.process_speech_event("uh", 0.95, True)  # Filler
        
        stats = self.handler.get_stats()
        
        assert stats['total_interruptions'] == 1
        assert stats['total_fillers_ignored'] == 2
        assert stats['agent_state'] == AgentState.SPEAKING.value
        
        # Reset stats
        self.handler.reset_stats()
        stats = self.handler.get_stats()
        
        assert stats['total_interruptions'] == 0
        assert stats['total_fillers_ignored'] == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
