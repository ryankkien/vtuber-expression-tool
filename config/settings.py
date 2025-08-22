from dataclasses import dataclass
from typing import Dict, Any, Optional
import json
from pathlib import Path


@dataclass
class AudioConfig:
    sample_rate: int = 16000
    frame_duration: int = 30
    vad_mode: int = 3
    device: Optional[int] = None
    min_speech_duration: float = 0.5


@dataclass
class LLMConfig:
    model_type: str = "ollama"  # "ollama" or "transformers"
    model_name: str = "phi3:mini"
    device: str = "auto"
    temperature: float = 0.7
    max_tokens: int = 200


@dataclass
class VTSConfig:
    host: str = "localhost"
    port: int = 8001
    plugin_name: str = "VTuber Expression Tool"
    plugin_developer: str = "VTuber Expression Tool"
    plugin_icon: Optional[str] = None
    connection_timeout: float = 10.0


@dataclass
class EmotionConfig:
    confidence_threshold: float = 0.3
    emotion_duration: float = 2.0
    cooldown_period: float = 1.0
    fallback_emotion: str = "neutral"


class Settings:
    def __init__(self, config_file: str = "config/settings.json"):
        self.config_file = Path(config_file)
        
        # default configurations
        self.audio = AudioConfig()
        self.llm = LLMConfig()
        self.vts = VTSConfig()
        self.emotion = EmotionConfig()
        
        self.load_config()
    
    def load_config(self):
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                
                # update audio config
                if "audio" in data:
                    audio_data = data["audio"]
                    self.audio = AudioConfig(**audio_data)
                
                # update llm config
                if "llm" in data:
                    llm_data = data["llm"]
                    self.llm = LLMConfig(**llm_data)
                
                # update vts config
                if "vts" in data:
                    vts_data = data["vts"]
                    self.vts = VTSConfig(**vts_data)
                
                # update emotion config
                if "emotion" in data:
                    emotion_data = data["emotion"]
                    self.emotion = EmotionConfig(**emotion_data)
                    
            except Exception as e:
                print(f"failed to load config: {e}")
    
    def save_config(self):
        self.config_file.parent.mkdir(exist_ok=True)
        
        data = {
            "audio": {
                "sample_rate": self.audio.sample_rate,
                "frame_duration": self.audio.frame_duration,
                "vad_mode": self.audio.vad_mode,
                "device": self.audio.device,
                "min_speech_duration": self.audio.min_speech_duration
            },
            "llm": {
                "model_type": self.llm.model_type,
                "model_name": self.llm.model_name,
                "device": self.llm.device,
                "temperature": self.llm.temperature,
                "max_tokens": self.llm.max_tokens
            },
            "vts": {
                "host": self.vts.host,
                "port": self.vts.port,
                "plugin_name": self.vts.plugin_name,
                "plugin_developer": self.vts.plugin_developer,
                "plugin_icon": self.vts.plugin_icon,
                "connection_timeout": self.vts.connection_timeout
            },
            "emotion": {
                "confidence_threshold": self.emotion.confidence_threshold,
                "emotion_duration": self.emotion.emotion_duration,
                "cooldown_period": self.emotion.cooldown_period,
                "fallback_emotion": self.emotion.fallback_emotion
            }
        }
        
        try:
            with open(self.config_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"failed to save config: {e}")
    
    def update_audio_device(self, device_id: int):
        self.audio.device = device_id
        self.save_config()
    
    def update_vts_port(self, port: int):
        self.vts.port = port
        self.save_config()
    
    def update_llm_model(self, model_type: str, model_name: str):
        self.llm.model_type = model_type
        self.llm.model_name = model_name
        self.save_config()
    
    def get_dict(self) -> Dict[str, Any]:
        return {
            "audio": self.audio.__dict__,
            "llm": self.llm.__dict__,
            "vts": self.vts.__dict__,
            "emotion": self.emotion.__dict__
        }