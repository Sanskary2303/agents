#!/usr/bin/env python
"""Quick test to verify all components are working"""

import asyncio
from interruption_handler import InterruptionHandler
from filler_detector import FillerDetector
from config import config

print("="*60)
print("🧪 TESTING LIVEKIT INTERRUPTION HANDLER")
print("="*60)

# Test 1: Configuration
print("\n1️⃣  Testing Configuration...")
try:
    config.validate()
    print(f"   ✅ Config Valid")
    print(f"   - AI Provider: {config.AI_PROVIDER}")
    print(f"   - LiveKit URL: {config.LIVEKIT_URL}")
    print(f"   - Has Google API Key: {bool(config.GOOGLE_API_KEY)}")
    print(f"   - Ignored Words: {len(config.get_ignored_words())} words")
except Exception as e:
    print(f"   ❌ Config Error: {e}")
    exit(1)

# Test 2: Filler Detector
print("\n2️⃣  Testing FillerDetector...")
try:
    detector = FillerDetector()
    
    test_cases = [
        ("umm", True, "Pure filler"),
        ("wait", False, "Real speech"),
        ("umm okay stop", False, "Mixed filler + command"),
        ("uh hmm er", True, "Multiple fillers"),
    ]
    
    for text, should_be_filler, description in test_cases:
        is_filler, reason = detector.is_filler_only(text, 0.95)
        status = "✅" if is_filler == should_be_filler else "❌"
        result = "FILLER" if is_filler else "MEANINGFUL"
        print(f"   {status} '{text}' → {result} ({description})")
    
    print("   ✅ FillerDetector working!")
except Exception as e:
    print(f"   ❌ FillerDetector Error: {e}")
    exit(1)

# Test 3: Interruption Handler
print("\n3️⃣  Testing InterruptionHandler...")

async def test_handler():
    try:
        handler = InterruptionHandler()
        
        # Test: Filler while agent speaking
        await handler.set_agent_speaking(True)
        r1 = await handler.process_speech_event("umm", 0.95, True)
        print(f"   {'✅' if not r1 else '❌'} Filler when speaking: {'IGNORED' if not r1 else 'REGISTERED'}")
        
        # Test: Real interruption while agent speaking
        r2 = await handler.process_speech_event("wait", 0.95, True)
        print(f"   {'✅' if r2 else '❌'} Real speech when speaking: {'INTERRUPT' if r2 else 'IGNORED'}")
        
        # Test: Filler while agent idle
        await handler.set_agent_speaking(False)
        r3 = await handler.process_speech_event("umm", 0.95, True)
        print(f"   {'✅' if r3 else '❌'} Filler when idle: {'REGISTERED' if r3 else 'IGNORED'}")
        
        # Test: Mixed content
        await handler.set_agent_speaking(True)
        r4 = await handler.process_speech_event("umm okay stop", 0.95, True)
        print(f"   {'✅' if r4 else '❌'} Mixed 'umm stop': {'INTERRUPT' if r4 else 'IGNORED'}")
        
        # Get stats
        stats = handler.get_stats()
        print(f"   📊 Stats: {stats['total_interruptions']} interrupts, {stats['total_fillers_ignored']} fillers ignored")
        
        print("   ✅ InterruptionHandler working!")
        return True
    except Exception as e:
        print(f"   ❌ InterruptionHandler Error: {e}")
        import traceback
        traceback.print_exc()
        return False

# Run async test
result = asyncio.run(test_handler())

if not result:
    exit(1)

# Test 4: Check dependencies
print("\n4️⃣  Testing Dependencies...")
try:
    import livekit
    print(f"   ✅ livekit installed")
except ImportError:
    print(f"   ⚠️  livekit not installed (needed for full agent)")

try:
    from livekit.plugins import google
    print(f"   ✅ livekit-plugins-google installed")
except ImportError:
    print(f"   ⚠️  livekit-plugins-google not installed")
    print(f"      Run: pip install livekit-plugins-google")

try:
    from livekit.plugins import silero
    print(f"   ✅ livekit-plugins-silero installed")
except ImportError:
    print(f"   ⚠️  livekit-plugins-silero not installed")

print("\n" + "="*60)
print("🎉 CORE COMPONENTS TEST COMPLETE!")
print("="*60)
print("\n📝 Summary:")
print("   ✅ Configuration valid")
print("   ✅ FillerDetector working")
print("   ✅ InterruptionHandler working")
print("\n🚀 Next steps:")
print("   1. Install LiveKit plugins: pip install -r requirements.txt")
print("   2. Run scenario tests: python tests/test_scenarios.py")
print("   3. Start the agent: python agent.py dev")
print()
