#!/usr/bin/env python3

import sys
import asyncio
from pathlib import Path

# add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from audio.speech_analyzer import SpeechAnalysis
from llm.decision_engine import DecisionEngine
from vts.client import VTubeStudioClient

async def test_live_emotions():
    print("=== live emotion testing ===")
    print("this will test each emotion with a 3 second delay")
    
    try:
        decision_engine = DecisionEngine(model_type="rule_based")
        vts_client = VTubeStudioClient()
        
        if not await vts_client.connect() or not await vts_client.authenticate():
            print("[ERROR] vts connection failed")
            return
        
        print("[OK] connected to vtubestudio")
        await decision_engine.update_from_vts(vts_client)
        
        # test emotions one by one
        emotions_to_test = [
            ("I'm so excited about this!", "happy"),
            ("I'm really sad about this", "sad"), 
            ("This is so frustrating!", "angry"),
            ("Wow, that's incredible!", "surprised"),
            ("Hello there", "neutral")
        ]
        
        for text, emotion in emotions_to_test:
            print(f"\ntesting: '{text}' -> {emotion}")
            
            # create analysis
            analysis = SpeechAnalysis(
                text=text,
                confidence=0.9,
                emotion=emotion,
                emotion_confidence=0.8,
                content_type="general",
                features={'rms_energy': 0.5}
            )
            
            # generate and execute commands
            commands = await decision_engine.generate_commands(analysis)
            
            for command in commands:
                if command.confidence < 0.3:
                    continue
                
                if command.command_type == "expression_trigger":
                    emotion = command.parameters.get("emotion")
                    print(f"  triggering {emotion} expression...")
                    
                    success = await vts_client.trigger_expression_by_emotion(emotion)
                    if success:
                        print(f"  [SUCCESS] {emotion} expression triggered!")
                    else:
                        print(f"  [FAILED] failed to trigger {emotion}")
            
            print("  waiting 3 seconds...")
            await asyncio.sleep(3)
        
        await vts_client.disconnect()
        print("\ntest complete - you should have seen all expressions!")
        
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_live_emotions())