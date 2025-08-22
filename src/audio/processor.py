import asyncio
import sounddevice as sd
import numpy as np
import webrtcvad
from typing import Optional, Callable, AsyncGenerator
import threading
import queue


class AudioProcessor:
    def __init__(
        self,
        sample_rate: int = 16000,
        frame_duration: int = 30,
        vad_mode: int = 3,
        device: Optional[int] = None,
    ):
        self.sample_rate = sample_rate
        self.frame_duration = frame_duration
        self.vad = webrtcvad.Vad(vad_mode)
        self.device = device
        
        self.frame_size = int(sample_rate * frame_duration / 1000)
        self.audio_queue = queue.Queue()
        self.is_recording = False
        
    def _audio_callback(self, indata, frames, time, status):
        if status:
            print(f"audio callback status: {status}")
        
        audio_data = indata[:, 0] if len(indata.shape) > 1 else indata
        audio_data = (audio_data * 32767).astype(np.int16)
        
        self.audio_queue.put(audio_data.copy())
    
    def start_recording(self):
        self.is_recording = True
        self.stream = sd.InputStream(
            callback=self._audio_callback,
            channels=1,
            samplerate=self.sample_rate,
            blocksize=self.frame_size,
            device=self.device,
            dtype=np.float32,
        )
        self.stream.start()
    
    def stop_recording(self):
        if hasattr(self, 'stream'):
            self.stream.stop()
            self.stream.close()
        self.is_recording = False
    
    def is_speech(self, audio_data: np.ndarray) -> bool:
        if len(audio_data) != self.frame_size:
            return False
        
        try:
            return self.vad.is_speech(audio_data.tobytes(), self.sample_rate)
        except Exception as e:
            print(f"vad error: {e}")
            return False
    
    async def get_audio_stream(self) -> AsyncGenerator[np.ndarray, None]:
        while self.is_recording:
            try:
                audio_data = self.audio_queue.get(timeout=0.1)
                yield audio_data
            except queue.Empty:
                await asyncio.sleep(0.01)
    
    async def get_speech_chunks(self, min_speech_duration: float = 0.5) -> AsyncGenerator[np.ndarray, None]:
        speech_buffer = []
        silence_counter = 0
        max_silence_frames = int(0.3 * self.sample_rate / self.frame_size)  # reduced from 0.5 to 0.3 seconds
        min_speech_frames = int(min_speech_duration * self.sample_rate / self.frame_size)
        
        async for audio_chunk in self.get_audio_stream():
            if self.is_speech(audio_chunk):
                speech_buffer.extend(audio_chunk)
                silence_counter = 0
            else:
                silence_counter += 1
                
                if len(speech_buffer) > 0:
                    speech_buffer.extend(audio_chunk)
                
                if silence_counter >= max_silence_frames and len(speech_buffer) >= min_speech_frames * self.frame_size:
                    yield np.array(speech_buffer, dtype=np.int16)
                    speech_buffer = []
                    silence_counter = 0
    
    def get_audio_features(self, audio_data: np.ndarray) -> dict:
        audio_float = audio_data.astype(np.float32) / 32767.0
        
        rms = np.sqrt(np.mean(audio_float**2))
        
        zero_crossing_rate = np.mean(np.abs(np.diff(np.sign(audio_float))))
        
        fft = np.abs(np.fft.fft(audio_float))
        freqs = np.fft.fftfreq(len(fft), 1/self.sample_rate)
        
        spectral_centroid = np.sum(freqs[:len(freqs)//2] * fft[:len(fft)//2]) / np.sum(fft[:len(fft)//2])
        
        return {
            'rms_energy': float(rms),
            'zero_crossing_rate': float(zero_crossing_rate),
            'spectral_centroid': float(spectral_centroid),
            'duration': len(audio_data) / self.sample_rate
        }