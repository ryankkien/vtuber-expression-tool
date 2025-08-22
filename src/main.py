import asyncio
import signal
import sys
from pathlib import Path
from typing import Optional
import logging

from audio.processor import AudioProcessor
from audio.speech_analyzer import SpeechAnalyzer
from llm.decision_engine import DecisionEngine
from vts.client import VTubeStudioClient
from session_logging.session_logger import SessionLogger


class VTuberExpressionTool:
    def __init__(self, config_path: str = "config/settings.json"):
        self.config_path = config_path
        self.running = False
        
        # components
        self.audio_processor = None
        self.speech_analyzer = None
        self.decision_engine = None
        self.vts_client = None
        self.session_logger = None
        
        # setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        
        # track background tasks
        self.background_tasks = set()
        
        # graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        self.logger.info("shutdown signal received")
        # set flag but don't stop immediately - let current processing finish
        self.running = False
        # cancel all background tasks
        for task in self.background_tasks:
            if not task.done():
                task.cancel()
    
    async def initialize(self):
        try:
            print(">>> STARTING INITIALIZATION <<<")
            self.logger.info("initializing vtuber expression tool...")
            
            # initialize audio processor
            print(">>> INITIALIZING AUDIO PROCESSOR <<<")
            self.audio_processor = AudioProcessor(
                sample_rate=16000,
                frame_duration=30,
                vad_mode=3
            )
            print(">>> AUDIO PROCESSOR READY <<<")
            
            # initialize speech analyzer
            print(">>> INITIALIZING SPEECH ANALYZER (loading whisper model) <<<")
            self.speech_analyzer = SpeechAnalyzer(model_size="tiny")
            print(">>> SPEECH ANALYZER READY <<<")
            
            # initialize decision engine
            print(">>> INITIALIZING DECISION ENGINE (will fallback to rule-based if ollama fails) <<<")
            self.decision_engine = DecisionEngine(
                model_type="ollama",
                model_name="qwen2.5:0.5b"
            )
            print(f">>> DECISION ENGINE READY (mode: {self.decision_engine.model_type}) <<<")
            
            # initialize session logger
            print(">>> INITIALIZING SESSION LOGGER <<<")
            self.session_logger = SessionLogger(
                log_directory="logs",
                auto_save_interval=10
            )
            print(">>> SESSION LOGGER READY <<<")
            
            # initialize vtubestudio client
            print(">>> INITIALIZING VTS CLIENT <<<")
            self.vts_client = VTubeStudioClient(
                host="localhost",
                port=8001,
                plugin_name="VTuber Expression Tool",
                plugin_developer="VTuber Expression Tool"
            )
            print(">>> VTS CLIENT READY <<<")
            
            # connect to vtubestudio
            print(">>> CONNECTING TO VTUBESTUDIO... <<<")
            if await self.vts_client.connect():
                print(">>> VTS CONNECTION SUCCESS <<<")
                self.logger.info("connected to vtubestudio")
                
                print(">>> AUTHENTICATING WITH VTS... <<<")
                if await self.vts_client.authenticate():
                    print(">>> VTS AUTHENTICATION SUCCESS <<<")
                    self.logger.info("authenticated with vtubestudio")
                    
                    # auto-discover available expressions and hotkeys
                    self.logger.info("discovering available expressions...")
                    print(">>> DISCOVERING EXPRESSIONS FROM VTS... <<<")
                    await self.decision_engine.update_from_vts(self.vts_client)
                    
                    # log what was discovered
                    expressions = getattr(self.decision_engine.expression_mapper, 'available_expressions', [])
                    hotkeys = await self.vts_client.get_hotkeys()
                    backgrounds = await self.vts_client.get_available_backgrounds()
                    parameters = await self.vts_client.get_model_parameters()
                    
                    print(f">>> DISCOVERED {len(expressions)} EXPRESSIONS: {expressions} <<<")
                    print(f">>> DISCOVERED {len(hotkeys)} HOTKEYS:")
                    for hk in hotkeys[:5]:  # show first 5
                        print(f"    - {hk.get('name', 'Unknown')} (ID: {hk.get('hotkeyID', 'N/A')}, Type: {hk.get('type', 'N/A')})")
                    if len(hotkeys) > 5:
                        print(f"    ... and {len(hotkeys)-5} more")
                    print(f">>> DISCOVERED {len(backgrounds)} BACKGROUNDS: {backgrounds} <<<")
                    print(f">>> DISCOVERED {len(parameters)} PARAMETERS (showing first 10):")
                    for param in parameters[:10]:
                        print(f"    - {param.get('name', 'Unknown')} (ID: {param.get('parameterID', 'N/A')})")
                    if len(parameters) > 10:
                        print(f"    ... and {len(parameters)-10} more parameters")
                    print(f">>> VTS API DISCOVERY COMPLETE <<<")
                    
                    self.logger.info(f"discovered {len(expressions)} expressions: {expressions}")
                    
                else:
                    print(">>> VTS AUTHENTICATION FAILED <<<")
                    self.logger.error("vtubestudio authentication failed")
                    return False
            else:
                print(">>> VTS CONNECTION FAILED <<<")
                self.logger.error("failed to connect to vtubestudio")
                return False
            
            # start audio recording
            print(">>> STARTING AUDIO RECORDING <<<")
            self.audio_processor.start_recording()
            print(">>> AUDIO RECORDING ACTIVE <<<")
            self.logger.info("audio recording started")
            
            print(">>> INITIALIZATION COMPLETE <<<")
            return True
            
        except Exception as e:
            self.logger.error(f"initialization failed: {e}")
            return False
    
    async def process_speech_chunk(self, audio_data):
        import time
        try:
            task_id = id(asyncio.current_task())
            start_time = time.time()
            print(f"\n>>> [TASK {task_id}] PROCESSING SPEECH CHUNK (length: {len(audio_data)}) <<<")
            
            # analyze speech
            print(f">>> [TASK {task_id}] ANALYZING SPEECH... <<<")
            speech_start = time.time()
            analysis = await self.speech_analyzer.analyze_speech(audio_data)
            speech_end = time.time()
            print(f">>> [TASK {task_id}] SPEECH ANALYSIS COMPLETE (took {speech_end-speech_start:.2f}s) <<<")
            
            if not analysis.text.strip():
                print(f">>> [TASK {task_id}] NO SPEECH DETECTED (empty transcription) <<<")
                return
            
            print(f">>> [TASK {task_id}] SPEECH DETECTED: '{analysis.text}' <<<")
            print(f">>> [TASK {task_id}] EMOTION: {analysis.emotion} (confidence: {analysis.emotion_confidence:.2f}) <<<")
            print(f">>> [TASK {task_id}] CONTENT TYPE: {analysis.content_type} <<<")
            if hasattr(analysis, 'background_change') and analysis.background_change:
                print(f">>> [TASK {task_id}] BACKGROUND CHANGE DETECTED: {analysis.background_change} <<<")
            
            self.logger.info(f"speech: '{analysis.text}' | emotion: {analysis.emotion} ({analysis.emotion_confidence:.2f}) | type: {analysis.content_type}")
            
            # log speech analysis
            print(f">>> [TASK {task_id}] LOGGING TO SESSION <<<")
            self.session_logger.log_speech_analysis(analysis)
            
            # generate vts commands
            print(f">>> [TASK {task_id}] GENERATING COMMANDS FOR EMOTION: {analysis.emotion} <<<")
            llm_start = time.time()
            commands = await self.decision_engine.generate_commands(analysis)
            llm_end = time.time()
            print(f">>> [TASK {task_id}] GENERATED {len(commands)} COMMANDS (took {llm_end-llm_start:.2f}s) <<<")
            
            if not commands:
                print(f">>> [TASK {task_id}] NO COMMANDS TO EXECUTE <<<")
                return
            
            # execute commands
            for i, command in enumerate(commands, 1):
                print(f">>> [TASK {task_id}] COMMAND {i}: {command.command_type} (confidence: {command.confidence:.2f}) <<<")
                print(f">>> [TASK {task_id}] PARAMETERS: {command.parameters} <<<")
                
                if command.confidence < 0.2:  # lowered threshold from 0.3 to 0.2
                    print(f">>> [TASK {task_id}] SKIPPING COMMAND {i} - LOW CONFIDENCE ({command.confidence:.2f}) <<<")
                    continue
                
                print(f">>> [TASK {task_id}] EXECUTING COMMAND {i}... <<<")
                
                if command.command_type == "expression_trigger":
                    emotion = command.parameters.get("emotion")
                    expression_file = command.parameters.get("expression_file")
                    expression_pattern = command.parameters.get("expression_pattern", command.parameters.get("matched_pattern", "unknown"))
                    
                    if expression_file:
                        print(f">>> EXECUTING: Trigger expression file '{expression_file}' for {emotion} <<<")
                        self.logger.info(f"triggering expression file: {expression_file} for emotion: {emotion} (confidence: {command.confidence:.2f})")
                        
                        # use new emotion switching method that clears previous emotions
                        success = await self.vts_client.set_emotion_expression(emotion, expression_file)
                        
                        # log expression trigger
                        self.session_logger.log_expression_trigger(emotion, expression_file, success)
                        
                        if success:
                            print(f">>> SUCCESS! TRIGGERED EXPRESSION {expression_file} FOR {emotion.upper()} <<<")
                            self.logger.info(f"successfully triggered expression {expression_file} for {emotion}")
                            
                            # schedule deactivation after longer duration
                            async def deactivate_later():
                                await asyncio.sleep(3.5)  # slightly longer to allow for better visual feedback
                                # only deactivate if this is still the current emotion
                                if self.vts_client.current_emotion == emotion and self.vts_client.current_expression_file == expression_file:
                                    await self.vts_client.clear_current_emotion()
                                    print(f">>> AUTO-DEACTIVATED: {expression_file} <<<")
                            
                            asyncio.create_task(deactivate_later())
                        else:
                            print(f">>> FAILED! Could not trigger expression {expression_file} for {emotion} <<<")
                            self.logger.warning(f"failed to trigger expression {expression_file} for {emotion}")
                    else:
                        # fallback to old emotion-based system
                        print(f">>> EXECUTING: Trigger {expression_pattern} expression for {emotion} (fallback mode) <<<")
                        self.logger.info(f"triggering expression: {expression_pattern} for emotion: {emotion} (confidence: {command.confidence:.2f})")
                        
                        success = await self.vts_client.trigger_expression_by_emotion(emotion)
                        
                        if success:
                            print(f">>> SUCCESS! TRIGGERED {emotion.upper()} EXPRESSION <<<")
                            self.logger.info(f"successfully triggered {emotion} expression")
                        else:
                            print(f">>> FAILED! Could not trigger {emotion} expression <<<")
                            self.logger.warning(f"failed to trigger expression for {emotion}")
                
                elif command.command_type == "hotkey_trigger":
                    hotkey_id = command.parameters.get("hotkey_id")
                    item_instance_id = command.parameters.get("item_instance_id", "")
                    
                    print(f">>> [TASK {task_id}] TRIGGERING HOTKEY: {hotkey_id} <<<")
                    
                    # check if this is a simple emotion name that needs mapping to expression
                    emotion_to_expression = {
                        'angry': 'SignAngry.exp3.json',
                        'sad': 'EyesCry.exp3.json', 
                        'happy': 'EyesLove.exp3.json',
                        'surprised': 'SignShock.exp3.json',
                        'shock': 'SignShock.exp3.json',
                        'love': 'EyesLove.exp3.json',
                        'cry': 'EyesCry.exp3.json'
                    }
                    
                    if hotkey_id in emotion_to_expression:
                        expression_file = emotion_to_expression[hotkey_id]
                        print(f">>> [TASK {task_id}] MAPPING {hotkey_id} -> {expression_file} <<<")
                        success = await self.vts_client.set_emotion_expression(hotkey_id, expression_file)
                        
                        if success:
                            print(f">>> [TASK {task_id}] SUCCESS! ACTIVATED EXPRESSION {expression_file} <<<")
                            self.logger.info(f"activated expression {expression_file} for {hotkey_id}")
                            
                            # schedule deactivation
                            async def deactivate_later():
                                await asyncio.sleep(3.5)
                                # only deactivate if this is still the current emotion
                                if self.vts_client.current_emotion == hotkey_id and self.vts_client.current_expression_file == expression_file:
                                    await self.vts_client.clear_current_emotion()
                                    print(f">>> AUTO-DEACTIVATED: {expression_file} <<<")
                            
                            asyncio.create_task(deactivate_later())
                        else:
                            print(f">>> [TASK {task_id}] FAILED! Could not activate expression {expression_file} <<<")
                            self.logger.warning(f"failed to activate expression {expression_file}")
                    else:
                        # try actual hotkey trigger
                        success = await self.vts_client.trigger_hotkey(hotkey_id, item_instance_id)
                        if success:
                            print(f">>> [TASK {task_id}] SUCCESS! TRIGGERED HOTKEY {hotkey_id} <<<")
                            self.logger.info(f"triggered hotkey: {hotkey_id}")
                        else:
                            print(f">>> [TASK {task_id}] FAILED! Could not trigger hotkey {hotkey_id} <<<")
                            self.logger.warning(f"failed to trigger hotkey: {hotkey_id}")
                
                elif command.command_type == "parameter_change":
                    param_id = command.parameters.get("parameter_id")
                    value = command.parameters.get("value")
                    
                    if param_id and value is not None:
                        success = await self.vts_client.set_parameter_value(param_id, value)
                        if success:
                            self.logger.info(f"set parameter {param_id} to {value}")
                        else:
                            self.logger.warning(f"failed to set parameter {param_id}")
                
                elif command.command_type == "background_change":
                    background = command.parameters.get("background")
                    
                    if background:
                        print(f">>> EXECUTING: Change background to '{background}' <<<")
                        self.logger.info(f"changing background to: {background} (confidence: {command.confidence:.2f})")
                        
                        success = await self.vts_client.change_background(background)
                        
                        # log background change
                        self.session_logger.log_background_change(background, success)
                        
                        if success:
                            print(f">>> SUCCESS! CHANGED BACKGROUND TO {background.upper()} <<<")
                            self.logger.info(f"successfully changed background to {background}")
                        else:
                            print(f">>> FAILED! Could not change background to {background} <<<")
                            self.logger.warning(f"failed to change background to {background}")
                
                elif command.command_type == "no_action":
                    reason = command.parameters.get("reason", "no action requested")
                    print(f">>> NO ACTION: {reason} <<<")
                    self.logger.info(f"no action taken: {reason}")
                
                else:
                    print(f">>> UNKNOWN COMMAND TYPE: {command.command_type} <<<")
                
                print(f">>> COMMAND {i} COMPLETE <<<")
        
            total_time = time.time() - start_time
            print(f">>> [TASK {task_id}] SPEECH PROCESSING COMPLETE (total: {total_time:.2f}s) <<<\n")
        
        except Exception as e:
            print(f">>> [TASK {task_id}] ERROR IN SPEECH PROCESSING: {e} <<<")
            self.logger.error(f"speech processing error: {e}")
            import traceback
            print(f">>> [TASK {task_id}] TRACEBACK:")
            traceback.print_exc()
            print(f">>> [TASK {task_id}] ERROR HANDLING COMPLETE <<<")
    
    async def run(self):
        print(">>> STARTING VTUBER EXPRESSION TOOL <<<")
        if not await self.initialize():
            print(">>> INITIALIZATION FAILED - EXITING <<<")
            return
        
        self.running = True
        print(">>> TOOL IS NOW RUNNING <<<")
        self.logger.info("vtuber expression tool started")
        
        try:
            # main processing loop
            print(">>> ENTERING MAIN LOOP <<<")
            print(">>> LISTENING FOR SPEECH... <<<")
            print(">>> (Say something to test: 'I'm excited', 'no expression', 'let's move to the beach') <<<")
            
            chunk_count = 0
            async for speech_chunk in self.audio_processor.get_speech_chunks(min_speech_duration=0.3):
                if not self.running:
                    print(">>> STOPPING - RUNNING FLAG SET TO FALSE <<<")
                    break
                
                chunk_count += 1
                print(f">>> SPEECH CHUNK #{chunk_count} DETECTED - PROCESSING SYNCHRONOUSLY... <<<")
                
                # process synchronously (no background tasks)
                await self.process_speech_chunk(speech_chunk)
                
                print(f">>> CHUNK #{chunk_count} PROCESSING COMPLETE <<<")
                print(">>> READY FOR NEXT SPEECH CHUNK... <<<")
                
        except Exception as e:
            self.logger.error(f"main loop error: {e}")
        
        finally:
            await self.cleanup()
    
    async def cleanup(self):
        print(">>> STARTING CLEANUP <<<")
        self.logger.info("cleaning up...")
        
        # no background tasks to wait for in synchronous mode
        print(">>> STOPPING AUDIO RECORDING <<<")
        if self.audio_processor:
            self.audio_processor.stop_recording()
        
        print(">>> DISCONNECTING FROM VTS <<<")
        if self.vts_client:
            await self.vts_client.disconnect()
        
        # end session and save logs
        print(">>> SAVING SESSION LOGS <<<")
        if self.session_logger:
            try:
                saved_files = self.session_logger.end_session()
                stats = self.session_logger.get_session_stats()
                
                print(f">>> SESSION COMPLETE! <<<")
                print(f">>> Duration: {stats['duration']} <<<")
                print(f">>> Speech Events: {stats['speech_events']} <<<")
                print(f">>> Subtitle Entries: {stats['subtitle_entries']} <<<")
                print(f">>> Files Saved: {list(saved_files.keys())} <<<")
                
                self.logger.info(f"session ended - saved files: {saved_files}")
            except Exception as e:
                self.logger.error(f"failed to save session logs: {e}")
        
        print(">>> CLEANUP COMPLETE <<<")
        self.logger.info("cleanup complete")


async def main():
    tool = VTuberExpressionTool()
    await tool.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nshutdown requested")
    except Exception as e:
        print(f"fatal error: {e}")
        sys.exit(1)