"""
Test dynamic word list updates at runtime
"""

import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from interruption_handler import InterruptionHandler
from config import config


async def test_dynamic_updates():
    """Test dynamic word list management"""
    
    print("\n" + "="*60)
    print("Testing Dynamic Word List Updates")
    print("="*60)
    
    handler = InterruptionHandler()
    
    # Initial state
    print(f"\nInitial ignored words: {config.get_ignored_words()}")
    
    # Set agent to speaking
    await handler.set_agent_speaking(True)
    
    # Test 1: Add a new word
    print("\n--- Test 1: Add 'like' to ignored words ---")
    
    # Before adding
    result = await handler.process_speech_event("like", 0.95, True)
    print(f"Before: 'like' -> {'IGNORED' if not result else 'REGISTERED'}")
    
    # Add the word
    handler.add_ignored_word("like")
    print(f"Added 'like' to ignored words")
    print(f"Current ignored words: {config.get_ignored_words()}")
    
    # After adding
    result = await handler.process_speech_event("like", 0.95, True)
    print(f"After: 'like' -> {'IGNORED' if not result else 'REGISTERED'}")
    
    # Test 2: Remove a word
    print("\n--- Test 2: Remove 'umm' from ignored words ---")
    
    # Before removing
    result = await handler.process_speech_event("umm", 0.95, True)
    print(f"Before: 'umm' -> {'IGNORED' if not result else 'REGISTERED'}")
    
    # Remove the word
    handler.remove_ignored_word("umm")
    print(f"Removed 'umm' from ignored words")
    print(f"Current ignored words: {config.get_ignored_words()}")
    
    # After removing
    result = await handler.process_speech_event("umm", 0.95, True)
    print(f"After: 'umm' -> {'IGNORED' if not result else 'REGISTERED'}")
    
    # Test 3: Replace entire list
    print("\n--- Test 3: Replace entire word list ---")
    
    new_words = {"uh", "um", "ah", "er", "like", "you know"}
    handler.update_ignored_words(new_words)
    print(f"Updated to new word list: {new_words}")
    
    # Test the new list
    test_words = [
        ("uh", True),  # Should be ignored
        ("like", True),  # Should be ignored
        ("umm", False),  # Should NOT be ignored (not in new list)
        ("you know", True),  # Should be ignored
    ]
    
    print("\nTesting new word list:")
    for word, should_ignore in test_words:
        result = await handler.process_speech_event(word, 0.95, True)
        actual_ignored = not result
        status = "✓" if actual_ignored == should_ignore else "✗"
        print(f"  {status} '{word}': {'IGNORED' if actual_ignored else 'REGISTERED'} "
              f"(expected: {'IGNORED' if should_ignore else 'REGISTERED'})")
    
    # Test 4: Multi-language support
    print("\n--- Test 4: Multi-language filler words ---")
    
    multilingual_words = {
        "uh", "umm", "hmm",  # English
        "haan", "achha", "theek",  # Hindi
        "este", "pues",  # Spanish
    }
    
    handler.update_ignored_words(multilingual_words)
    print(f"Set multilingual word list: {multilingual_words}")
    
    # Test multilingual fillers
    test_fillers = ["uh", "haan", "este", "achha"]
    print("\nTesting multilingual fillers:")
    for filler in test_fillers:
        result = await handler.process_speech_event(filler, 0.95, True)
        print(f"  '{filler}': {'IGNORED ✓' if not result else 'REGISTERED ✗'}")
    
    # Print final statistics
    print("\n" + "="*60)
    print("Final Statistics")
    print("="*60)
    stats = handler.get_stats()
    print(f"Total Interruptions: {stats['total_interruptions']}")
    print(f"Total Fillers Ignored: {stats['total_fillers_ignored']}")
    print(f"Current Ignored Words ({stats['ignored_words_count']}): {config.get_ignored_words()}")
    
    print("\n" + "="*60)
    print("Dynamic Update Test Complete!")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(test_dynamic_updates())
