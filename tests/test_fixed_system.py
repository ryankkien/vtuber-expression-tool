#!/usr/bin/env python3

import sys
import asyncio
from pathlib import Path

# add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from audio.speech_analyzer import SpeechAnalysis
from llm.decision_engine import DecisionEngine
from vts.client import VTubeStudioClient

async def test_fixed_system():
    print("=== testing fixed rule-based system ===")
    
    # test phrases
    test_phrases = [
        ("I'm so excited about this!", "happy"),
        ("This is absolutely amazing!", "happy"),
        ("I'm really sad about this", "sad"),
        ("This is so frustrating!", "angry"),
        ("Wow, that's incredible!", "surprised"),
        ("I don't understand what's happening", "confused")
    ]
    
    try:
        # initialize components
        decision_engine = DecisionEngine(model_type="rule_based")
        vts_client = VTubeStudioClient()
        
        # connect to vts
        if await vts_client.connect() and await vts_client.authenticate():
            print("[OK] connected to vtubestudio")
            await decision_engine.update_from_vts(vts_client)
        else:
            print("[ERROR] vts connection failed - testing without vts")
        
        print(f"\ntesting {len(test_phrases)} scenarios...\n")
        
        for i, (text, expected_emotion) in enumerate(test_phrases, 1):
            print(f"{i}. testing: \"{text}\"")
            
            # create mock analysis
            analysis = SpeechAnalysis(
                text=text,
                confidence=0.9,
                emotion=expected_emotion,
                emotion_confidence=0.7,
                content_type="general",
                features={'rms_energy': 0.5}
            )
            
            # generate commands
            commands = await decision_engine.generate_commands(analysis)
            
            print(f"   emotion: {analysis.emotion} (confidence: {analysis.emotion_confidence:.2f})")
            print(f"   generated {len(commands)} commands:")
            
            for cmd in commands:
                print(f"   -> {cmd.command_type}: {cmd.parameters} (confidence: {cmd.confidence:.2f})")
                
                # test execution if connected
                if vts_client.is_connected and cmd.command_type == "expression_trigger":
                    emotion = cmd.parameters.get("emotion")
                    success = await vts_client.trigger_expression_by_emotion(emotion)
                    if success:
                        print(f"   [SUCCESS] triggered {emotion} expression")
                        await asyncio.sleep(1.5)  # pause between expressions
                    else:
                        print(f"   [FAILED] could not trigger {emotion}")
            
            print()
        
        if vts_client.is_connected:
            await vts_client.disconnect()
        
        print("=== test complete ===")
        
    except Exception as e:
        print(f"[ERROR] test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_fixed_system())