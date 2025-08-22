import asyncio
import numpy as np
import whisper
from typing import Dict, List, Optional, Tuple
import librosa
from dataclasses import dataclass
import re


@dataclass
class SpeechAnalysis:
    text: str
    confidence: float
    emotion: str
    emotion_confidence: float
    content_type: str
    features: Dict
    background_change: Optional[str] = None


class SpeechAnalyzer:
    def __init__(self, model_size: str = "tiny"):
        self.whisper_model = whisper.load_model(model_size)
        self.emotion_keywords = {
            'happy': ['happy', 'excited', 'joy', 'great', 'awesome', 'love', 'amazing', 'fantastic', 'wonderful', 'haha', 'lol'],
            'sad': ['sad', 'disappointed', 'down', 'upset', 'crying', 'depressed', 'awful', 'terrible', 'horrible'],
            'angry': ['angry', 'mad', 'frustrated', 'annoyed', 'rage', 'furious', 'pissed', 'irritated'],
            'surprised': ['wow', 'omg', 'whoa', 'amazing', 'incredible', 'unbelievable', 'shocking'],
            'neutral': ['ok', 'alright', 'sure', 'yeah', 'hmm', 'well'],
            'confused': ['confused', 'what', 'huh', 'dont understand', 'unclear', 'puzzled'],
            'none': ['no expression', 'no emotion', 'stay neutral', 'no reaction', 'dont react', 'keep still']
        }
        
        self.content_patterns = {
            'gaming': r'\b(game|gaming|play|level|boss|death|died|kill|shot|win|lose|score|fps|rpg|mmo)\b',
            'chatting': r'\b(chat|viewers|followers|subscribe|donation|stream|live|comment)\b',
            'technical': r'\b(computer|software|bug|error|code|program|install|update|crash)\b',
            'reaction': r'\b(watch|watching|video|movie|show|episode|react|reaction)\b'
        }
        
        self.background_patterns = {
            'beach': r'\b(beach|ocean|sand|waves|shore|seaside|coast)\b',
            'room': r'\b(room|bedroom|my room|personal room|own room|private room)\b',
            'office': r'\b(office|workspace|work|desk|professional)\b',
            'park': r'\b(park|garden|outdoor|outside|nature|trees)\b',
            'space': r'\b(space|galaxy|stars|cosmic|universe|nebula)\b',
            'city': r'\b(city|urban|downtown|street|building|metropolis)\b',
            'forest': r'\b(forest|woods|jungle|trees|wilderness)\b',
            'studio': r'\b(studio|recording|broadcast|streaming)\b'
        }
        
        self.background_trigger_patterns = [
            r'let\'?s\s+(?:go\s+to|move\s+to|visit|head\s+to)\s+(?:the\s+)?(\w+)',
            r'take\s+(?:me|us)\s+to\s+(?:the\s+)?(\w+)',
            r'change\s+(?:background|scene)\s+to\s+(?:the\s+)?(\w+)',
            r'switch\s+to\s+(?:the\s+)?(\w+)\s+(?:background|scene)',
            r'(?:go|move)\s+to\s+(?:the\s+)?(\w+)'
        ]
    
    async def transcribe_audio(self, audio_data: np.ndarray, sample_rate: int = 16000) -> Tuple[str, float]:
        print(f"    >>> WHISPER: Processing {len(audio_data)} samples ({len(audio_data)/sample_rate:.2f}s of audio)")
        audio_float = audio_data.astype(np.float32) / 32767.0
        
        if sample_rate != 16000:
            audio_float = librosa.resample(audio_float, orig_sr=sample_rate, target_sr=16000)
        
        try:
            import time
            whisper_start = time.time()
            result = self.whisper_model.transcribe(audio_float, language="en")
            whisper_end = time.time()
            print(f"    >>> WHISPER: Transcription took {whisper_end-whisper_start:.2f}s")
            text = result["text"].strip()
            
            avg_confidence = 0.0
            if "segments" in result:
                confidences = []
                for segment in result["segments"]:
                    if "avg_logprob" in segment:
                        confidences.append(np.exp(segment["avg_logprob"]))
                if confidences:
                    avg_confidence = np.mean(confidences)
            
            return text, avg_confidence
        except Exception as e:
            print(f"transcription error: {e}")
            return "", 0.0
    
    def analyze_emotion_from_text(self, text: str) -> Tuple[str, float]:
        text_lower = text.lower()
        emotion_scores = {}
        
        for emotion, keywords in self.emotion_keywords.items():
            score = 0
            for keyword in keywords:
                score += len(re.findall(r'\b' + re.escape(keyword) + r'\b', text_lower))
            emotion_scores[emotion] = score
        
        if not any(emotion_scores.values()):
            return 'neutral', 0.5
        
        best_emotion = max(emotion_scores, key=emotion_scores.get)
        max_score = emotion_scores[best_emotion]
        total_words = len(text.split())
        
        # improved confidence calculation - give more weight to detected emotions
        if max_score > 0:
            confidence = min(0.4 + (max_score * 0.3), 1.0)  # base confidence of 0.4 if emotion detected
        else:
            confidence = 0.2  # low confidence for neutral
        
        return best_emotion, confidence
    
    def analyze_emotion_from_audio(self, audio_data: np.ndarray, sample_rate: int = 16000) -> Tuple[str, float]:
        audio_float = audio_data.astype(np.float32) / 32767.0
        
        if len(audio_float) == 0:
            return 'neutral', 0.0
        
        try:
            # basic audio features for emotion detection
            rms = np.sqrt(np.mean(audio_float**2))
            zcr = np.mean(librosa.feature.zero_crossing_rate(audio_float)[0])
            
            # spectral features
            stft = librosa.stft(audio_float)
            magnitude = np.abs(stft)
            spectral_centroid = np.mean(librosa.feature.spectral_centroid(S=magnitude)[0])
            
            # pitch/fundamental frequency
            pitches, magnitudes = librosa.piptrack(y=audio_float, sr=sample_rate)
            pitch_mean = np.mean(pitches[pitches > 0]) if np.any(pitches > 0) else 0
            
            # improved rule-based emotion detection with better thresholds
            print(f"   audio features: rms={rms:.4f}, zcr={zcr:.4f}, centroid={spectral_centroid:.1f}, pitch={pitch_mean:.1f}")
            
            # excitement: high energy + bright tone
            if rms > 0.03 and spectral_centroid > 1500:
                return 'excited', 0.6
            # anger: high zero crossing rate (harsh/rough voice)
            elif zcr > 0.08 and rms > 0.02:
                return 'angry', 0.6
            # surprise: high pitch
            elif pitch_mean > 180 and rms > 0.015:
                return 'surprised', 0.6
            # sadness: very low energy AND low spectral centroid
            elif rms < 0.015 and spectral_centroid < 800:
                return 'sad', 0.5
            # default to neutral with low confidence so text analysis takes precedence
            else:
                return 'neutral', 0.3
                
        except Exception as e:
            print(f"audio emotion analysis error: {e}")
            return 'neutral', 0.0
    
    def detect_content_type(self, text: str) -> str:
        text_lower = text.lower()
        
        for content_type, pattern in self.content_patterns.items():
            if re.search(pattern, text_lower):
                return content_type
        
        return 'general'
    
    def detect_background_change(self, text: str) -> Optional[str]:
        text_lower = text.lower()
        
        for trigger_pattern in self.background_trigger_patterns:
            match = re.search(trigger_pattern, text_lower)
            if match:
                potential_location = match.group(1).lower()
                
                for background_name, background_pattern in self.background_patterns.items():
                    if re.search(background_pattern.replace(r'\b', ''), potential_location):
                        return background_name
                
                return potential_location
        
        return None
    
    async def analyze_speech(self, audio_data: np.ndarray, sample_rate: int = 16000) -> SpeechAnalysis:
        text, transcription_confidence = await self.transcribe_audio(audio_data, sample_rate)
        
        if not text:
            return SpeechAnalysis(
                text="",
                confidence=0.0,
                emotion="neutral",
                emotion_confidence=0.0,
                content_type="general",
                features={}
            )
        
        text_emotion, text_emotion_conf = self.analyze_emotion_from_text(text)
        audio_emotion, audio_emotion_conf = self.analyze_emotion_from_audio(audio_data, sample_rate)
        
        # combine text and audio emotion analysis
        if text_emotion_conf > audio_emotion_conf:
            final_emotion = text_emotion
            final_emotion_conf = text_emotion_conf
        else:
            final_emotion = audio_emotion
            final_emotion_conf = audio_emotion_conf
        
        content_type = self.detect_content_type(text)
        background_change = self.detect_background_change(text)
        
        # audio features for additional context
        audio_float = audio_data.astype(np.float32) / 32767.0
        features = {
            'rms_energy': float(np.sqrt(np.mean(audio_float**2))),
            'duration': len(audio_data) / sample_rate,
            'word_count': len(text.split()),
            'speaking_rate': len(text.split()) / (len(audio_data) / sample_rate) if len(audio_data) > 0 else 0
        }
        
        return SpeechAnalysis(
            text=text,
            confidence=transcription_confidence,
            emotion=final_emotion,
            emotion_confidence=final_emotion_conf,
            content_type=content_type,
            features=features,
            background_change=background_change
        )