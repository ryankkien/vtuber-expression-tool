#!/usr/bin/env python3

import asyncio
import signal
import sys
from pathlib import Path
import logging

# add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from audio.processor import AudioProcessor
from audio.speech_analyzer import SpeechAnalyzer
from vts.client import VTubeStudioClient


class SimpleExpressionTool:
    def __init__(self):
        self.running = False
        self.audio_processor = None
        self.speech_analyzer = None
        self.vts_client = None
        
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)
        
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        self.logger.info("shutdown signal received")
        self.running = False
    
    async def initialize(self):
        try:
            self.logger.info("initializing simple expression tool...")
            
            # audio processor
            self.audio_processor = AudioProcessor(sample_rate=16000, device=1)  # NVIDIA Broadcast
            
            # speech analyzer
            self.speech_analyzer = SpeechAnalyzer(model_size="tiny")
            
            # vtubestudio client
            self.vts_client = VTubeStudioClient()
            
            # connect to vts
            if await self.vts_client.connect():
                self.logger.info("connected to vtubestudio")
                if await self.vts_client.authenticate():
                    self.logger.info("authenticated with vtubestudio")
                else:
                    self.logger.error("authentication failed")
                    return False
            else:
                self.logger.error("connection failed")
                return False
            
            # start audio
            self.audio_processor.start_recording()
            self.logger.info("audio recording started")
            
            return True
            
        except Exception as e:
            self.logger.error(f"initialization failed: {e}")
            return False
    
    async def process_speech(self, audio_data):
        try:
            # analyze speech
            analysis = await self.speech_analyzer.analyze_speech(audio_data)
            
            if not analysis.text.strip():
                return
            
            self.logger.info(f"speech: '{analysis.text}'")
            self.logger.info(f"emotion: {analysis.emotion} (confidence: {analysis.emotion_confidence:.2f})")
            
            # direct expression triggering (no llm)
            if analysis.emotion_confidence > 0.4:  # only trigger if confident
                success = await self.vts_client.trigger_expression_by_emotion(analysis.emotion)
                if success:
                    self.logger.info(f"✓ triggered {analysis.emotion} expression")
                else:
                    self.logger.info(f"✗ no expression found for {analysis.emotion}")
        
        except Exception as e:
            self.logger.error(f"speech processing error: {e}")
    
    async def run(self):
        if not await self.initialize():
            return
        
        self.running = True
        self.logger.info("simple expression tool started - speak to test!")
        
        try:
            async for speech_chunk in self.audio_processor.get_speech_chunks():
                if not self.running:
                    break
                
                asyncio.create_task(self.process_speech(speech_chunk))
                
        except Exception as e:
            self.logger.error(f"main loop error: {e}")
        finally:
            await self.cleanup()
    
    async def cleanup(self):
        self.logger.info("cleaning up...")
        if self.audio_processor:
            self.audio_processor.stop_recording()
        if self.vts_client:
            await self.vts_client.disconnect()
        self.logger.info("cleanup complete")


async def main():
    tool = SimpleExpressionTool()
    await tool.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nshutdown requested")
    except Exception as e:
        print(f"fatal error: {e}")
        sys.exit(1)