import pytest
import numpy as np
import asyncio
from src.audio.processor import AudioProcessor
from src.audio.speech_analyzer import SpeechAnalyzer


@pytest.fixture
def audio_processor():
    return AudioProcessor(sample_rate=16000, frame_duration=30)


@pytest.fixture
def speech_analyzer():
    return SpeechAnalyzer(model_size="tiny")


def test_audio_processor_initialization(audio_processor):
    assert audio_processor.sample_rate == 16000
    assert audio_processor.frame_duration == 30
    assert audio_processor.frame_size == 480  # 16000 * 30 / 1000


def test_audio_features():
    processor = AudioProcessor()
    
    # generate test audio
    duration = 1.0
    sample_rate = 16000
    frequency = 440  # A4 note
    
    t = np.linspace(0, duration, int(sample_rate * duration))
    audio_data = (np.sin(2 * np.pi * frequency * t) * 32767).astype(np.int16)
    
    features = processor.get_audio_features(audio_data)
    
    assert 'rms_energy' in features
    assert 'zero_crossing_rate' in features
    assert 'spectral_centroid' in features
    assert 'duration' in features
    assert features['duration'] == pytest.approx(duration, rel=0.1)


def test_speech_analyzer_emotion_detection():
    analyzer = SpeechAnalyzer()
    
    test_cases = [
        ("I'm so happy today!", "happy"),
        ("This is terrible and awful", "sad"),
        ("I'm so angry right now", "angry"),
        ("Wow that's amazing!", "surprised"),
        ("I don't understand this", "confused")
    ]
    
    for text, expected_emotion in test_cases:
        emotion, confidence = analyzer.analyze_emotion_from_text(text)
        assert emotion == expected_emotion
        assert 0 <= confidence <= 1


def test_content_type_detection():
    analyzer = SpeechAnalyzer()
    
    test_cases = [
        ("Let's play this game", "gaming"),
        ("Thanks for the follow chat", "chatting"),
        ("My computer crashed again", "technical"),
        ("Let's watch this video together", "reaction")
    ]
    
    for text, expected_type in test_cases:
        content_type = analyzer.detect_content_type(text)
        assert content_type == expected_type


@pytest.mark.asyncio
async def test_speech_analysis():
    analyzer = SpeechAnalyzer()
    
    # generate test audio (silence)
    duration = 1.0
    sample_rate = 16000
    audio_data = np.zeros(int(sample_rate * duration), dtype=np.int16)
    
    analysis = await analyzer.analyze_speech(audio_data, sample_rate)
    
    assert hasattr(analysis, 'text')
    assert hasattr(analysis, 'confidence')
    assert hasattr(analysis, 'emotion')
    assert hasattr(analysis, 'emotion_confidence')
    assert hasattr(analysis, 'content_type')
    assert hasattr(analysis, 'features')


if __name__ == "__main__":
    pytest.main([__file__])