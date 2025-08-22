#!/usr/bin/env python3

import asyncio
import numpy as np
import sounddevice as sd
from pathlib import Path
import sys

# add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.audio.processor import AudioProcessor
from src.audio.speech_analyzer import SpeechAnalyzer


async def test_audio_devices():
    print("=== audio devices ===")
    devices = sd.query_devices()
    
    for i, device in enumerate(devices):
        device_type = []
        if device['max_input_channels'] > 0:
            device_type.append("input")
        if device['max_output_channels'] > 0:
            device_type.append("output")
        
        print(f"{i}: {device['name']} ({', '.join(device_type)})")
        print(f"   sample rate: {device['default_samplerate']}")
        print(f"   channels: in={device['max_input_channels']}, out={device['max_output_channels']}")
        print()


async def test_audio_levels(device_id=None, duration=10):
    print(f"=== audio level test (device {device_id}, {duration}s) ===")
    
    processor = AudioProcessor(device=device_id)
    processor.start_recording()
    
    try:
        start_time = asyncio.get_event_loop().time()
        async for audio_chunk in processor.get_audio_stream():
            current_time = asyncio.get_event_loop().time()
            if current_time - start_time > duration:
                break
            
            # calculate audio level
            audio_float = audio_chunk.astype(np.float32) / 32767.0
            rms = np.sqrt(np.mean(audio_float**2))
            
            # voice activity detection
            is_speech = processor.is_speech(audio_chunk)
            
            print(f"audio level: {rms:.4f} | speech: {'YES' if is_speech else 'NO'}")
            
            await asyncio.sleep(0.1)
    
    finally:
        processor.stop_recording()


async def test_speech_recognition(device_id=None):
    print(f"=== speech recognition test (device {device_id}) ===")
    print("speak into microphone... (ctrl+c to stop)")
    
    processor = AudioProcessor(device=device_id)
    analyzer = SpeechAnalyzer(model_size="tiny")
    
    processor.start_recording()
    
    try:
        async for speech_chunk in processor.get_speech_chunks():
            print("\nprocessing speech...")
            
            analysis = await analyzer.analyze_speech(speech_chunk)
            
            if analysis.text.strip():
                print(f"text: '{analysis.text}'")
                print(f"emotion: {analysis.emotion} (confidence: {analysis.emotion_confidence:.2f})")
                print(f"content type: {analysis.content_type}")
                print(f"features: {analysis.features}")
            else:
                print("no speech detected")
            
            print("-" * 50)
    
    except KeyboardInterrupt:
        print("\nstopping...")
    finally:
        processor.stop_recording()


async def test_emotion_detection():
    print("=== emotion detection test ===")
    
    analyzer = SpeechAnalyzer()
    
    test_phrases = [
        "I'm so happy today!",
        "This game is amazing!",
        "I'm really sad about this",
        "This is so frustrating!",
        "Wow, that was incredible!",
        "I don't understand what's happening",
        "Let's play this new game",
        "Thanks for the follow, chat!",
        "My computer is having issues"
    ]
    
    for phrase in test_phrases:
        # analyze text emotion
        emotion, confidence = analyzer.analyze_emotion_from_text(phrase)
        content_type = analyzer.detect_content_type(phrase)
        
        print(f"'{phrase}'")
        print(f"  emotion: {emotion} ({confidence:.2f})")
        print(f"  content: {content_type}")
        print()


async def main():
    if len(sys.argv) < 2:
        print("usage: python audio_test.py <command> [options]")
        print("commands:")
        print("  devices - list audio devices")
        print("  levels [device_id] [duration] - test audio levels")
        print("  speech [device_id] - test speech recognition")
        print("  emotion - test emotion detection")
        return
    
    command = sys.argv[1]
    
    if command == "devices":
        await test_audio_devices()
    
    elif command == "levels":
        device_id = int(sys.argv[2]) if len(sys.argv) > 2 else None
        duration = int(sys.argv[3]) if len(sys.argv) > 3 else 10
        await test_audio_levels(device_id, duration)
    
    elif command == "speech":
        device_id = int(sys.argv[2]) if len(sys.argv) > 2 else None
        await test_speech_recognition(device_id)
    
    elif command == "emotion":
        await test_emotion_detection()
    
    else:
        print(f"unknown command: {command}")


if __name__ == "__main__":
    asyncio.run(main())