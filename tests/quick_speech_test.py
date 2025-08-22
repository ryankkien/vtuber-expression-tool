#!/usr/bin/env python3

import sys
import asyncio
from pathlib import Path

# add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from audio.processor import AudioProcessor
from audio.speech_analyzer import SpeechAnalyzer

async def quick_speech_test():
    print("=== quick speech test (10 seconds) ===")
    print("say something emotional - 'I'm excited!' or 'I'm sad' etc.")
    print("press ctrl+c to stop early")
    
    processor = AudioProcessor(device=1)  # NVIDIA Broadcast
    analyzer = SpeechAnalyzer(model_size="tiny")
    
    processor.start_recording()
    
    try:
        count = 0
        async for speech_chunk in processor.get_speech_chunks():
            count += 1
            print(f"\n[{count}] processing speech...")
            
            analysis = await analyzer.analyze_speech(speech_chunk)
            
            if analysis.text.strip():
                print(f"text: '{analysis.text}'")
                print(f"final emotion: {analysis.emotion} (confidence: {analysis.emotion_confidence:.2f})")
                print(f"content type: {analysis.content_type}")
            else:
                print("no speech detected")
            
            if count >= 3:  # stop after 3 speech chunks
                break
    
    except KeyboardInterrupt:
        print("\nstopped by user")
    finally:
        processor.stop_recording()
        print("test complete")

if __name__ == "__main__":
    asyncio.run(quick_speech_test())