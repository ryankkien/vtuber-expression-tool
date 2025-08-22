import json
import csv
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import sys
sys.path.append(str(Path(__file__).parent.parent))

from audio.speech_analyzer import SpeechAnalysis


@dataclass
class SessionEvent:
    timestamp: str
    event_type: str  # 'speech', 'expression', 'background_change', 'session_start', 'session_end'
    data: Dict
    
    
@dataclass
class SubtitleEntry:
    start_time: str
    end_time: str
    text: str
    emotion: str
    confidence: float


class SessionLogger:
    def __init__(self, log_directory: str = "logs", auto_save_interval: int = 30):
        self.log_directory = Path(log_directory)
        self.log_directory.mkdir(exist_ok=True)
        
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_start_time = datetime.now()
        self.auto_save_interval = auto_save_interval
        
        self.events: List[SessionEvent] = []
        self.subtitle_entries: List[SubtitleEntry] = []
        
        self.log_session_event("session_start", {
            "session_id": self.session_id,
            "start_time": self.session_start_time.isoformat()
        })
        
        print(f">>> SESSION LOGGER: Started session {self.session_id} <<<")
    
    def log_session_event(self, event_type: str, data: Dict):
        """log a session event with timestamp"""
        event = SessionEvent(
            timestamp=datetime.now().isoformat(),
            event_type=event_type,
            data=data
        )
        self.events.append(event)
        
        if len(self.events) % self.auto_save_interval == 0:
            self.auto_save()
    
    def log_speech_analysis(self, analysis: SpeechAnalysis):
        """log speech analysis results"""
        self.log_session_event("speech", {
            "text": analysis.text,
            "emotion": analysis.emotion,
            "emotion_confidence": analysis.emotion_confidence,
            "content_type": analysis.content_type,
            "background_change": analysis.background_change,
            "features": analysis.features
        })
        
        if analysis.text.strip():
            self.add_subtitle_entry(analysis)
    
    def log_expression_trigger(self, emotion: str, expression_file: str, success: bool):
        """log expression trigger events"""
        self.log_session_event("expression", {
            "emotion": emotion,
            "expression_file": expression_file,
            "success": success
        })
    
    def log_background_change(self, background: str, success: bool):
        """log background change events"""
        self.log_session_event("background_change", {
            "background": background,
            "success": success
        })
    
    def add_subtitle_entry(self, analysis: SpeechAnalysis):
        """add subtitle entry with timing"""
        current_time = datetime.now()
        duration = analysis.features.get('duration', 3.0)
        
        start_time = (current_time - timedelta(seconds=duration))
        end_time = current_time
        
        start_str = self._format_subtitle_time(start_time)
        end_str = self._format_subtitle_time(end_time)
        
        entry = SubtitleEntry(
            start_time=start_str,
            end_time=end_str,
            text=analysis.text,
            emotion=analysis.emotion,
            confidence=analysis.emotion_confidence
        )
        
        self.subtitle_entries.append(entry)
    
    def _format_subtitle_time(self, dt: datetime) -> str:
        """format datetime for subtitle timestamps"""
        elapsed = dt - self.session_start_time
        total_seconds = int(elapsed.total_seconds())
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        milliseconds = int(elapsed.microseconds / 1000)
        
        return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"
    
    def auto_save(self):
        """automatically save session data"""
        try:
            self.save_session_json()
        except Exception as e:
            print(f">>> SESSION LOGGER: Auto-save failed: {e} <<<")
    
    def save_session_json(self, custom_path: Optional[str] = None) -> str:
        """save session data as json"""
        if custom_path:
            file_path = Path(custom_path)
        else:
            file_path = self.log_directory / f"session_{self.session_id}.json"
        
        session_data = {
            "session_id": self.session_id,
            "start_time": self.session_start_time.isoformat(),
            "end_time": datetime.now().isoformat(),
            "events": [asdict(event) for event in self.events],
            "subtitle_entries": [asdict(entry) for entry in self.subtitle_entries]
        }
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, indent=2, ensure_ascii=False)
        
        print(f">>> SESSION LOGGER: Saved session to {file_path} <<<")
        return str(file_path)
    
    def export_subtitles_srt(self, custom_path: Optional[str] = None) -> str:
        """export subtitles in srt format"""
        if custom_path:
            file_path = Path(custom_path)
        else:
            file_path = self.log_directory / f"subtitles_{self.session_id}.srt"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            for i, entry in enumerate(self.subtitle_entries, 1):
                f.write(f"{i}\n")
                f.write(f"{entry.start_time} --> {entry.end_time}\n")
                f.write(f"{entry.text}\n\n")
        
        print(f">>> SESSION LOGGER: Exported SRT subtitles to {file_path} <<<")
        return str(file_path)
    
    def export_subtitles_webvtt(self, custom_path: Optional[str] = None) -> str:
        """export subtitles in webvtt format"""
        if custom_path:
            file_path = Path(custom_path)
        else:
            file_path = self.log_directory / f"subtitles_{self.session_id}.vtt"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write("WEBVTT\n\n")
            
            for entry in self.subtitle_entries:
                # convert srt time format to webvtt (replace comma with dot)
                start_webvtt = entry.start_time.replace(',', '.')
                end_webvtt = entry.end_time.replace(',', '.')
                
                f.write(f"{start_webvtt} --> {end_webvtt}\n")
                f.write(f"{entry.text}\n\n")
        
        print(f">>> SESSION LOGGER: Exported WebVTT subtitles to {file_path} <<<")
        return str(file_path)
    
    def export_transcript_txt(self, custom_path: Optional[str] = None) -> str:
        """export plain text transcript with timestamps"""
        if custom_path:
            file_path = Path(custom_path)
        else:
            file_path = self.log_directory / f"transcript_{self.session_id}.txt"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"Transcript for Session {self.session_id}\n")
            f.write(f"Started: {self.session_start_time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            for entry in self.subtitle_entries:
                timestamp = entry.start_time.split('.')[0] if '.' in entry.start_time else entry.start_time.split(',')[0]
                f.write(f"[{timestamp}] {entry.text}\n")
        
        print(f">>> SESSION LOGGER: Exported transcript to {file_path} <<<")
        return str(file_path)
    
    def end_session(self) -> Dict[str, str]:
        """end session and save all formats"""
        self.log_session_event("session_end", {
            "session_id": self.session_id,
            "end_time": datetime.now().isoformat(),
            "total_events": len(self.events),
            "total_subtitles": len(self.subtitle_entries)
        })
        
        # save all formats
        saved_files = {
            "json": self.save_session_json(),
            "srt": self.export_subtitles_srt(),
            "webvtt": self.export_subtitles_webvtt(),
            "transcript": self.export_transcript_txt()
        }
        
        print(f">>> SESSION LOGGER: Session {self.session_id} ended. Saved {len(saved_files)} files <<<")
        return saved_files
    
    def get_session_stats(self) -> Dict:
        """get session statistics"""
        speech_events = [e for e in self.events if e.event_type == "speech"]
        expression_events = [e for e in self.events if e.event_type == "expression"]
        background_events = [e for e in self.events if e.event_type == "background_change"]
        
        return {
            "session_id": self.session_id,
            "duration": str(datetime.now() - self.session_start_time),
            "total_events": len(self.events),
            "speech_events": len(speech_events),
            "expression_events": len(expression_events),
            "background_events": len(background_events),
            "subtitle_entries": len(self.subtitle_entries)
        }