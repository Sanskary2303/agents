"""
Unit tests for FillerDetector module
"""

import pytest
from filler_detector import FillerDetector, FillerAnalyzer


class TestFillerDetector:
    """Test suite for filler word detection"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.detector = FillerDetector(
            ignored_words={'uh', 'umm', 'hmm', 'haan', 'er', 'ah'}
        )
    
    def test_pure_filler_detection(self):
        """Test detection of pure filler words"""
        test_cases = [
            ("uh", True),
            ("umm", True),
            ("hmm yeah", True),  # 'yeah' not in ignored set, but let's test
            ("er", True),
            ("UH", True),  # Case insensitive
            ("Umm...", True),  # With punctuation
        ]
        
        for text, expected_is_filler in test_cases:
            is_filler, reason = self.detector.is_filler_only(text, confidence=1.0)
            if expected_is_filler:
                assert is_filler, f"'{text}' should be detected as filler"
            else:
                assert not is_filler, f"'{text}' should not be detected as filler"
    
    def test_meaningful_content_detection(self):
        """Test detection of meaningful speech"""
        test_cases = [
            "wait one second",
            "stop that",
            "no not that one",
            "umm okay stop",  # Mixed: has 'stop'
            "hello there",
            "I need help",
        ]
        
        for text in test_cases:
            is_filler, reason = self.detector.is_filler_only(text, confidence=1.0)
            assert not is_filler, f"'{text}' should contain meaningful content"
    
    def test_confidence_threshold(self):
        """Test that low confidence triggers filler classification"""
        text = "hello"  # Normally meaningful
        
        # High confidence - should be meaningful
        is_filler, _ = self.detector.is_filler_only(text, confidence=0.9)
        assert not is_filler
        
        # Low confidence - should be treated as filler
        is_filler, reason = self.detector.is_filler_only(text, confidence=0.3)
        assert is_filler
        assert "confidence" in reason.lower()
    
    def test_empty_text(self):
        """Test handling of empty text"""
        test_cases = ["", "   ", "\n\t"]
        
        for text in test_cases:
            is_filler, reason = self.detector.is_filler_only(text, confidence=1.0)
            assert is_filler, f"Empty text '{repr(text)}' should be treated as filler"
    
    def test_extract_meaningful_content(self):
        """Test extraction of non-filler content"""
        test_cases = [
            ("umm hello there", "hello there"),
            ("uh wait a second", "wait a second"),
            ("just stop", "just stop"),
            ("umm", ""),
        ]
        
        for input_text, expected_output in test_cases:
            output = self.detector.extract_meaningful_content(input_text)
            assert output == expected_output, \
                f"Expected '{expected_output}', got '{output}'"
    
    def test_interruption_keywords(self):
        """Test detection of interruption keywords"""
        test_cases = [
            ("wait", True),
            ("stop that", True),
            ("no", True),
            ("actually", True),
            ("hello", False),
            ("umm", False),
        ]
        
        for text, expected in test_cases:
            has_keywords = self.detector.contains_interruption_keywords(text)
            assert has_keywords == expected, \
                f"'{text}' keyword detection failed"
    
    def test_dynamic_word_updates(self):
        """Test dynamic updating of ignored words"""
        # Initially 'okay' should be meaningful
        is_filler, _ = self.detector.is_filler_only("okay", confidence=1.0)
        assert not is_filler
        
        # Add 'okay' to ignored words
        self.detector.add_ignored_word("okay")
        
        # Now 'okay' should be filler
        is_filler, _ = self.detector.is_filler_only("okay", confidence=1.0)
        assert is_filler
        
        # Remove it
        self.detector.remove_ignored_word("okay")
        
        # Back to meaningful
        is_filler, _ = self.detector.is_filler_only("okay", confidence=1.0)
        assert not is_filler
    
    def test_case_insensitivity(self):
        """Test that detection is case-insensitive"""
        test_cases = ["uh", "UH", "Uh", "uH"]
        
        for text in test_cases:
            is_filler, _ = self.detector.is_filler_only(text, confidence=1.0)
            assert is_filler, f"'{text}' should be detected regardless of case"
    
    def test_mixed_filler_and_command(self):
        """Test mixed filler + meaningful content scenarios"""
        test_cases = [
            ("umm okay stop", False),  # Has 'stop' keyword
            ("uh wait", False),  # Has 'wait' keyword
            ("hmm no", False),  # Has 'no' keyword
            ("umm hmm uh", True),  # Only fillers
        ]
        
        for text, expected_is_filler in test_cases:
            is_filler, _ = self.detector.is_filler_only(text, confidence=1.0)
            assert is_filler == expected_is_filler, \
                f"'{text}' classification incorrect"


class TestFillerAnalyzer:
    """Test suite for filler analysis and statistics"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.analyzer = FillerAnalyzer()
    
    def test_record_events(self):
        """Test recording of filler and valid events"""
        # Record some events
        self.analyzer.record_filler("umm", 0.95, "Only filler")
        self.analyzer.record_filler("uh", 0.98, "Only filler")
        self.analyzer.record_valid("hello", 0.99)
        
        stats = self.analyzer.get_stats()
        
        assert stats['filler_events'] == 2
        assert stats['valid_events'] == 1
        assert stats['total_events'] == 3
        assert 0.6 < stats['filler_ratio'] < 0.7  # Approximately 2/3
    
    def test_clear_stats(self):
        """Test clearing of statistics"""
        self.analyzer.record_filler("umm", 0.95, "test")
        self.analyzer.record_valid("hello", 0.99)
        
        # Clear
        self.analyzer.clear_stats()
        
        stats = self.analyzer.get_stats()
        assert stats['total_events'] == 0
        assert stats['filler_events'] == 0
        assert stats['valid_events'] == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
