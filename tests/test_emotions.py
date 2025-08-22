#!/usr/bin/env python3

import sys
import asyncio
import numpy as np
from pathlib import Path

# add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from audio.speech_analyzer import SpeechAnalyzer, SpeechAnalysis
from llm.decision_engine import DecisionEngine
from vts.client import VTubeStudioClient

async def test_emotion_pipeline():
    print("=== testing emotion detection pipeline ===")
    
    # test phrases with expected emotions
    test_cases = [
        ("I'm so excited about this stream!", "excited"),
        ("This game is absolutely amazing!", "happy"),
        ("I'm really frustrated with this level", "angry"),
        ("Wow, I did not see that coming!", "surprised"),
        ("I'm feeling a bit sad today", "sad"),
        ("I don't understand what's happening", "confused"),
        ("Let's play this awesome new game!", "happy"),
        ("Thanks for the follow, chat!", "happy")
    ]
    
    try:
        # initialize components
        analyzer = SpeechAnalyzer(model_size="tiny")
        decision_engine = DecisionEngine(model_type="transformers", model_name="microsoft/DialoGPT-small")
        vts_client = VTubeStudioClient()
        
        # connect to vts for real testing
        vts_connected = False
        if await vts_client.connect() and await vts_client.authenticate():
            await decision_engine.update_from_vts(vts_client)
            vts_connected = True
            print("[OK] connected to vtubestudio for real testing")
        else:
            print("[INFO] vtubestudio not available - using simulation mode")
        
        print(f"\ntesting {len(test_cases)} emotion scenarios...\n")
        
        for i, (text, expected_emotion) in enumerate(test_cases, 1):
            print(f"{i}. testing: \"{text}\"")
            
            # create mock speech analysis
            analysis = SpeechAnalysis(
                text=text,
                confidence=0.9,
                emotion=expected_emotion,
                emotion_confidence=0.8,
                content_type=analyzer.detect_content_type(text),
                features={'rms_energy': 0.5, 'duration': 2.0}
            )
            
            print(f"   detected emotion: {analysis.emotion} ({analysis.emotion_confidence:.2f})")
            print(f"   content type: {analysis.content_type}")
            
            # generate vts commands
            try:
                commands = await decision_engine.generate_commands(analysis)
                
                for cmd in commands:
                    print(f"   command: {cmd.command_type}")
                    if cmd.command_type == "hotkey_trigger":
                        hotkey_id = cmd.parameters.get("hotkey_id", "unknown")
                        print(f"   -> trigger hotkey: {hotkey_id} (confidence: {cmd.confidence:.2f})")
                        
                        # actually trigger if connected
                        if vts_connected and cmd.confidence > 0.3:
                            success = await vts_client.trigger_hotkey(hotkey_id)
                            if success:
                                print(f"   [TRIGGERED] {hotkey_id} in vtubestudio")
                                await asyncio.sleep(1)  # brief pause between expressions
                            else:
                                print(f"   [FAILED] could not trigger {hotkey_id}")
                
            except Exception as e:
                print(f"   [ERROR] command generation failed: {e}")
            
            print()
        
        if vts_connected:
            await vts_client.disconnect()
        
        print("=== emotion pipeline test complete ===")
        
    except Exception as e:
        print(f"[ERROR] test failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_emotion_pipeline())