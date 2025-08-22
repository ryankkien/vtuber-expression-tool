#!/usr/bin/env python3

import sys
import asyncio
from pathlib import Path

# add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from audio.speech_analyzer import SpeechAnalyzer
from vts.client import VTubeStudioClient
from llm.expression_mapper import ExpressionMapper

async def test_components():
    print("=== testing vtuber expression tool components ===")
    
    # test speech analyzer
    print("\n1. testing speech analyzer...")
    try:
        analyzer = SpeechAnalyzer(model_size="tiny")
        
        # test emotion detection
        emotion, conf = analyzer.analyze_emotion_from_text("I'm so excited about this!")
        print(f"   text emotion: {emotion} (confidence: {conf:.2f})")
        
        content_type = analyzer.detect_content_type("Let's play this game!")
        print(f"   content type: {content_type}")
        
        print("   [OK] speech analyzer working")
    except Exception as e:
        print(f"   [ERROR] speech analyzer error: {e}")
    
    # test vts client
    print("\n2. testing vtubestudio connection...")
    try:
        client = VTubeStudioClient()
        
        if await client.connect():
            print("   [OK] connected to vtubestudio")
            
            if await client.authenticate():
                print("   [OK] authenticated with vtubestudio")
                
                # test discovery
                print("\n3. testing capability discovery...")
                mapper = ExpressionMapper()
                await mapper.update_from_vts(client)
                
                print(f"   discovered {len(mapper.available_hotkeys)} hotkeys")
                if hasattr(mapper, 'available_expressions'):
                    print(f"   discovered {len(mapper.available_expressions)} expressions")
                
                print("   [OK] discovery working")
                
            else:
                print("   [ERROR] authentication failed")
            
            await client.disconnect()
        else:
            print("   [ERROR] connection failed - is vtubestudio running?")
    
    except Exception as e:
        print(f"   [ERROR] vtubestudio error: {e}")
    
    print("\n=== component test complete ===")

if __name__ == "__main__":
    asyncio.run(test_components())