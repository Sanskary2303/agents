"""
Test script for various real-world scenarios
Demonstrates the interruption handler behavior in different situations
"""

import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from interruption_handler import InterruptionHandler
from logger import interrupt_logger


class ScenarioTester:
    """Test various interruption scenarios"""
    
    def __init__(self):
        self.handler = InterruptionHandler()
        self.results = []
    
    async def run_scenario(self, name: str, agent_speaking: bool, text: str, confidence: float = 0.95):
        """Run a single test scenario"""
        print(f"\n{'='*60}")
        print(f"Scenario: {name}")
        print(f"Agent Speaking: {agent_speaking}")
        print(f"User Input: '{text}' (confidence: {confidence:.2f})")
        print(f"{'='*60}")
        
        await self.handler.set_agent_speaking(agent_speaking)
        
        result = await self.handler.process_speech_event(
            text=text,
            confidence=confidence,
            is_final=True
        )
        
        print(f"Result: {'INTERRUPT' if result else 'IGNORED'}")
        
        self.results.append({
            'name': name,
            'agent_speaking': agent_speaking,
            'text': text,
            'confidence': confidence,
            'should_interrupt': result
        })
        
        return result
    
    async def run_all_scenarios(self):
        """Run all test scenarios from the requirements"""
        
        print("\n" + "="*60)
        print("LiveKit Voice Interruption Handler - Scenario Tests")
        print("="*60)
        
        # Scenario 1: User filler while agent speaks
        await self.run_scenario(
            "Filler while agent speaks",
            agent_speaking=True,
            text="uh"
        )
        
        await self.run_scenario(
            "Another filler while agent speaks",
            agent_speaking=True,
            text="hmm"
        )
        
        await self.run_scenario(
            "Filler with punctuation",
            agent_speaking=True,
            text="umm..."
        )
        
        # Scenario 2: User real interruption
        await self.run_scenario(
            "Real interruption - wait",
            agent_speaking=True,
            text="wait one second"
        )
        
        await self.run_scenario(
            "Real interruption - no",
            agent_speaking=True,
            text="no not that one"
        )
        
        await self.run_scenario(
            "Real interruption - stop",
            agent_speaking=True,
            text="stop"
        )
        
        # Scenario 3: User filler while agent quiet
        await self.run_scenario(
            "Filler while agent idle",
            agent_speaking=False,
            text="umm"
        )
        
        # Scenario 4: Mixed filler and command
        await self.run_scenario(
            "Mixed filler + command",
            agent_speaking=True,
            text="umm okay stop"
        )
        
        await self.run_scenario(
            "Mixed filler + wait",
            agent_speaking=True,
            text="uh wait"
        )
        
        # Scenario 5: Background murmur (low confidence)
        await self.run_scenario(
            "Low confidence murmur",
            agent_speaking=True,
            text="hmm yeah",
            confidence=0.4
        )
        
        # Additional scenarios
        await self.run_scenario(
            "Normal speech while idle",
            agent_speaking=False,
            text="hello there"
        )
        
        await self.run_scenario(
            "Long meaningful speech during agent talk",
            agent_speaking=True,
            text="actually I need to ask you something"
        )
        
        await self.run_scenario(
            "Multiple fillers only",
            agent_speaking=True,
            text="umm uh hmm"
        )
        
        # Print summary
        self.print_summary()
    
    def print_summary(self):
        """Print test results summary"""
        print("\n" + "="*60)
        print("SUMMARY")
        print("="*60)
        
        stats = self.handler.get_stats()
        
        print(f"\nTotal Scenarios Run: {len(self.results)}")
        print(f"Valid Interruptions: {stats['total_interruptions']}")
        print(f"Fillers Ignored: {stats['total_fillers_ignored']}")
        
        print("\nDetailed Results:")
        print("-" * 60)
        
        for i, result in enumerate(self.results, 1):
            status = "✓ INTERRUPT" if result['should_interrupt'] else "✗ IGNORED"
            print(f"{i}. {result['name']}")
            print(f"   Input: '{result['text']}' | Agent: {result['agent_speaking']} | {status}")
        
        print("\n" + "="*60)
        print("Test Complete!")
        print("="*60)


async def main():
    """Main test execution"""
    tester = ScenarioTester()
    await tester.run_all_scenarios()


if __name__ == "__main__":
    # Run the scenarios
    asyncio.run(main())
