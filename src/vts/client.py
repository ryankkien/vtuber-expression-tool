import asyncio
import json
import websockets
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
import uuid
import os
from pathlib import Path


@dataclass
class VTSResponse:
    message_type: str
    data: Dict[str, Any]
    request_id: Optional[str] = None


class VTubeStudioClient:
    def __init__(
        self,
        host: str = "localhost",
        port: int = 8001,
        plugin_name: str = "VTuber Expression Tool",
        plugin_developer: str = "VTuber Expression Tool",
        plugin_icon: Optional[str] = None
    ):
        self.host = host
        self.port = port
        self.uri = f"ws://{host}:{port}"
        
        self.plugin_name = plugin_name
        self.plugin_developer = plugin_developer
        self.plugin_icon = plugin_icon
        
        self.websocket = None
        self.auth_token = None
        self.is_connected = False
        self.is_authenticated = False
        
        self.response_handlers = {}
        self.event_handlers = {}
        
        # track active expressions with cooldowns
        self.active_expressions = {}
        self.expression_cooldowns = {}
        
        # track current emotion state for clearing
        self.current_emotion = None
        self.current_expression_file = None
        
        self._load_auth_token()
    
    def _load_auth_token(self):
        auth_file = Path("config") / "vts_auth.json"
        if auth_file.exists():
            try:
                with open(auth_file, 'r') as f:
                    data = json.load(f)
                    self.auth_token = data.get("auth_token")
            except Exception as e:
                print(f"failed to load auth token: {e}")
    
    def _save_auth_token(self):
        auth_file = Path("config") / "vts_auth.json"
        auth_file.parent.mkdir(exist_ok=True)
        
        try:
            with open(auth_file, 'w') as f:
                json.dump({"auth_token": self.auth_token}, f)
        except Exception as e:
            print(f"failed to save auth token: {e}")
    
    async def connect(self) -> bool:
        try:
            self.websocket = await websockets.connect(self.uri)
            self.is_connected = True
            
            # start message handler
            asyncio.create_task(self._message_handler())
            
            return True
        except Exception as e:
            print(f"connection failed: {e}")
            return False
    
    async def disconnect(self):
        if self.websocket:
            await self.websocket.close()
        self.is_connected = False
        self.is_authenticated = False
    
    async def _reconnect(self) -> bool:
        """attempt to reconnect to vtubestudio"""
        try:
            print(">>> VTS: Disconnecting existing connection...")
            await self.disconnect()
            
            print(">>> VTS: Connecting...")
            if await self.connect():
                print(">>> VTS: Authenticating...")
                if await self.authenticate():
                    print(">>> VTS: Reconnection successful!")
                    return True
                else:
                    print(">>> VTS: Authentication failed during reconnection")
            else:
                print(">>> VTS: Connection failed during reconnection")
            return False
        except Exception as e:
            print(f">>> VTS: Reconnection error: {e}")
            return False
    
    async def _message_handler(self):
        try:
            async for message in self.websocket:
                data = json.loads(message)
                
                message_type = data.get("messageType")
                request_id = data.get("requestID")
                
                response = VTSResponse(
                    message_type=message_type,
                    data=data.get("data", {}),
                    request_id=request_id
                )
                
                if request_id and request_id in self.response_handlers:
                    handler = self.response_handlers.pop(request_id)
                    handler(response)
                
                # handle events
                if message_type in self.event_handlers:
                    for handler in self.event_handlers[message_type]:
                        asyncio.create_task(handler(response))
                        
        except websockets.exceptions.ConnectionClosed as e:
            print(f">>> VTS: WebSocket connection closed: {e}")
            self.is_connected = False
            self.is_authenticated = False
        except Exception as e:
            print(f">>> VTS: Message handler error: {e}")
            self.is_connected = False
            self.is_authenticated = False
    
    async def _send_request(self, message_type: str, data: Dict = None) -> VTSResponse:
        if not self.is_connected or not self.websocket:
            raise ConnectionError("not connected to vtubestudio")
        
        request_id = str(uuid.uuid4())
        request = {
            "apiName": "VTubeStudioPublicAPI",
            "apiVersion": "1.0",
            "requestID": request_id,
            "messageType": message_type,
            "data": data or {}
        }
        
        future = asyncio.Future()
        self.response_handlers[request_id] = future.set_result
        
        try:
            await self.websocket.send(json.dumps(request))
        except (websockets.exceptions.ConnectionClosed, ConnectionResetError) as e:
            self.response_handlers.pop(request_id, None)
            self.is_connected = False
            self.is_authenticated = False
            raise ConnectionError(f"connection lost during send: {e}")
        
        try:
            response = await asyncio.wait_for(future, timeout=10.0)
            return response
        except asyncio.TimeoutError:
            self.response_handlers.pop(request_id, None)
            raise TimeoutError("request timeout")
    
    async def authenticate(self) -> bool:
        if self.auth_token:
            try:
                response = await self._send_request("AuthenticationRequest", {
                    "pluginName": self.plugin_name,
                    "pluginDeveloper": self.plugin_developer,
                    "authenticationToken": self.auth_token
                })
                
                if response.data.get("authenticated"):
                    self.is_authenticated = True
                    return True
            except Exception as e:
                print(f"auth with token failed: {e}")
        
        # request new token
        try:
            response = await self._send_request("AuthenticationTokenRequest", {
                "pluginName": self.plugin_name,
                "pluginDeveloper": self.plugin_developer,
                "pluginIcon": self.plugin_icon
            })
            
            self.auth_token = response.data.get("authenticationToken")
            if self.auth_token:
                self._save_auth_token()
                print(f"new auth token received. please approve plugin in vtubestudio")
                return await self.authenticate()
            
        except Exception as e:
            print(f"token request failed: {e}")
        
        return False
    
    async def trigger_hotkey(self, hotkey_id: str, item_instance_id: str = "") -> bool:
        try:
            # check connection before sending
            if not self.is_connected or not self.websocket:
                print(">>> VTS: Connection lost, attempting to reconnect...")
                if await self._reconnect():
                    print(">>> VTS: Reconnected successfully")
                else:
                    print(">>> VTS: Reconnection failed")
                    return False
            
            response = await self._send_request("HotkeyTriggerRequest", {
                "hotkeyID": hotkey_id,
                "itemInstanceID": item_instance_id
            })
            return True
        except Exception as e:
            print(f">>> VTS: Hotkey trigger failed: {e}")
            print(">>> VTS: Attempting to reconnect and retry...")
            if await self._reconnect():
                try:
                    response = await self._send_request("HotkeyTriggerRequest", {
                        "hotkeyID": hotkey_id,
                        "itemInstanceID": item_instance_id
                    })
                    print(">>> VTS: Retry successful after reconnection")
                    return True
                except Exception as retry_error:
                    print(f">>> VTS: Retry failed: {retry_error}")
            return False
    
    async def get_hotkeys(self) -> List[Dict]:
        try:
            response = await self._send_request("HotkeysInCurrentModelRequest")
            return response.data.get("availableHotkeys", [])
        except Exception as e:
            print(f"get hotkeys failed: {e}")
            return []
    
    async def set_parameter_value(self, parameter_id: str, value: float) -> bool:
        try:
            response = await self._send_request("InjectParameterDataRequest", {
                "faceFound": False,
                "mode": "set",
                "parameterValues": [{
                    "id": parameter_id,
                    "value": value
                }]
            })
            return True
        except Exception as e:
            print(f"parameter set failed: {e}")
            return False
    
    async def get_current_model(self) -> Optional[Dict]:
        try:
            response = await self._send_request("CurrentModelRequest")
            return response.data
        except Exception as e:
            print(f"get current model failed: {e}")
            return None
    
    async def load_model(self, model_id: str) -> bool:
        try:
            response = await self._send_request("ModelLoadRequest", {
                "modelID": model_id
            })
            return True
        except Exception as e:
            print(f"model load failed: {e}")
            return False
    
    def add_event_handler(self, message_type: str, handler: Callable):
        if message_type not in self.event_handlers:
            self.event_handlers[message_type] = []
        self.event_handlers[message_type].append(handler)
    
    async def get_statistics(self) -> Optional[Dict]:
        try:
            response = await self._send_request("StatisticsRequest")
            return response.data
        except Exception as e:
            print(f"get statistics failed: {e}")
            return None
    
    async def get_expressions(self) -> List[Dict]:
        """get all available expressions from current model"""
        try:
            response = await self._send_request("ExpressionStateRequest", {
                "details": True,
                "expressionFile": ""
            })
            return response.data.get("expressions", [])
        except Exception as e:
            print(f"get expressions failed: {e}")
            return []
    
    async def get_expression_state(self, expression_file: str = "") -> Optional[Dict]:
        """get current expression state and available expressions"""
        try:
            response = await self._send_request("ExpressionStateRequest", {
                "details": True,
                "expressionFile": expression_file
            })
            return response.data
        except Exception as e:
            print(f"get expression state failed: {e}")
            return None
    
    async def activate_expression(self, expression_file: str, active: bool = True) -> bool:
        """activate or deactivate an expression"""
        try:
            # check connection before sending
            if not self.is_connected or not self.websocket:
                print(">>> VTS: Connection lost, attempting to reconnect...")
                if await self._reconnect():
                    print(">>> VTS: Reconnected successfully")
                else:
                    print(">>> VTS: Reconnection failed")
                    return False
            
            response = await self._send_request("ExpressionActivationRequest", {
                "expressionFile": expression_file,
                "active": active
            })
            return True
        except Exception as e:
            print(f">>> VTS: Expression activation failed: {e}")
            print(">>> VTS: Attempting to reconnect and retry...")
            if await self._reconnect():
                try:
                    response = await self._send_request("ExpressionActivationRequest", {
                        "expressionFile": expression_file,
                        "active": active
                    })
                    print(">>> VTS: Expression retry successful after reconnection")
                    return True
                except Exception as retry_error:
                    print(f">>> VTS: Expression retry failed: {retry_error}")
            return False
    
    async def trigger_expression_by_emotion(self, emotion: str) -> bool:
        """trigger expression based on emotion using available expressions"""
        import asyncio
        import time
        
        # improved pattern matching for discovered expressions
        emotion_to_patterns = {
            'happy': ['love', 'smile', 'joy'],
            'sad': ['cry', 'tear', 'sad'],
            'angry': ['angry', 'mad', 'rage'],
            'surprised': ['shock', 'surprise', 'wow'],
            'excited': ['love', 'smile', 'excited'],
            'confused': ['think', 'question', 'confused']
        }
        
        if emotion not in emotion_to_patterns:
            print(f">>> VTS: Unknown emotion '{emotion}' <<<")
            return False
        
        # check cooldown
        current_time = time.time()
        if emotion in self.expression_cooldowns:
            if current_time - self.expression_cooldowns[emotion] < 1.5:  # 1.5 second cooldown
                print(f">>> VTS: Emotion '{emotion}' is on cooldown <<<")
                return False
        
        # get available expressions
        expressions = await self.get_expressions()
        expression_files = [e.get('file', '') for e in expressions]
        
        # find matching expression with improved matching
        print(f">>> VTS: Looking for expression matching emotion '{emotion}' <<<")
        print(f">>> VTS: Available expressions: {expression_files} <<<")
        
        best_match = None
        for pattern in emotion_to_patterns[emotion]:
            print(f">>> VTS: Trying pattern '{pattern}' <<<")
            for expr_file in expression_files:
                expr_lower = expr_file.lower()
                if pattern.lower() in expr_lower:
                    print(f">>> VTS: MATCH! Found {expr_file} for pattern '{pattern}' <<<")
                    best_match = expr_file
                    break
            if best_match:
                break
        
        if not best_match:
            print(f">>> VTS: No matching expression found for emotion '{emotion}' <<<")
            print(f">>> VTS: Searched patterns: {emotion_to_patterns[emotion]} <<<")
            return False
        
        # deactivate any currently active expression for this emotion
        if emotion in self.active_expressions:
            await self.activate_expression(self.active_expressions[emotion], False)
            print(f">>> VTS: Deactivated previous expression for {emotion} <<<")
        
        # activate new expression
        print(f">>> VTS: Activating {best_match} for emotion {emotion} <<<")
        success = await self.activate_expression(best_match, True)
        
        if success:
            print(f">>> VTS: Expression {best_match} activated successfully <<<")
            self.active_expressions[emotion] = best_match
            self.expression_cooldowns[emotion] = current_time
            
            # schedule deactivation after 2.5 seconds
            async def deactivate_later():
                await asyncio.sleep(2.5)
                if emotion in self.active_expressions and self.active_expressions[emotion] == best_match:
                    await self.activate_expression(best_match, False)
                    self.active_expressions.pop(emotion, None)
                    print(f">>> VTS: Expression {best_match} auto-deactivated <<<")
            
            asyncio.create_task(deactivate_later())
        else:
            print(f">>> VTS: Failed to activate {best_match} <<<")
        
        return success
    
    async def get_available_models(self) -> List[Dict]:
        """get list of available models"""
        try:
            response = await self._send_request("AvailableModelsRequest")
            return response.data.get("availableModels", [])
        except Exception as e:
            print(f"get available models failed: {e}")
            return []
    
    async def get_model_parameters(self) -> List[Dict]:
        """get available parameters for current model"""
        try:
            response = await self._send_request("InputParameterListRequest")
            return response.data.get("defaultParameters", [])
        except Exception as e:
            print(f"get model parameters failed: {e}")
            return []
    
    async def get_available_backgrounds(self) -> List[str]:
        """get list of available backgrounds from hotkeys"""
        try:
            hotkeys = await self.get_hotkeys()
            backgrounds = []
            
            for hotkey in hotkeys:
                if hotkey.get("type") == "ChangeBackground":
                    bg_name = hotkey.get("file", "")
                    if bg_name and bg_name not in backgrounds:
                        backgrounds.append(bg_name)
            
            print(f">>> VTS: Found {len(backgrounds)} available backgrounds: {backgrounds} <<<")
            return backgrounds
        except Exception as e:
            print(f"get available backgrounds failed: {e}")
            return []
    
    async def clear_current_emotion(self) -> bool:
        """clear currently active emotion expression before switching to new one"""
        if self.current_expression_file:
            print(f">>> VTS: Clearing current emotion '{self.current_emotion}' (file: {self.current_expression_file}) <<<")
            success = await self.activate_expression(self.current_expression_file, False)
            if success:
                print(f">>> VTS: Successfully cleared {self.current_expression_file} <<<")
            else:
                print(f">>> VTS: Failed to clear {self.current_expression_file} <<<")
            
            self.current_emotion = None
            self.current_expression_file = None
            return success
        return True
    
    async def set_emotion_expression(self, emotion: str, expression_file: str) -> bool:
        """set emotion expression with automatic clearing of previous emotion"""
        try:
            # clear current emotion if it's different
            if self.current_emotion and self.current_emotion != emotion:
                await self.clear_current_emotion()
            
            # activate new expression
            print(f">>> VTS: Setting emotion '{emotion}' with expression '{expression_file}' <<<")
            success = await self.activate_expression(expression_file, True)
            
            if success:
                # update tracking
                self.current_emotion = emotion
                self.current_expression_file = expression_file
                print(f">>> VTS: Successfully set emotion '{emotion}' <<<")
            else:
                print(f">>> VTS: Failed to set emotion '{emotion}' <<<")
            
            return success
            
        except Exception as e:
            print(f"set emotion expression failed: {e}")
            return False
    
    async def change_background(self, background_name: str) -> bool:
        """change background by triggering appropriate hotkey"""
        try:
            hotkeys = await self.get_hotkeys()
            
            # find background hotkey that matches the requested background
            matching_hotkey = None
            for hotkey in hotkeys:
                if hotkey.get("type") == "ChangeBackground":
                    bg_file = hotkey.get("file", "").lower()
                    if background_name.lower() in bg_file or bg_file in background_name.lower():
                        matching_hotkey = hotkey
                        break
            
            if not matching_hotkey:
                print(f">>> VTS: No hotkey found for background '{background_name}' <<<")
                return False
            
            hotkey_id = matching_hotkey.get("hotkeyID")
            print(f">>> VTS: Changing background to '{background_name}' using hotkey {hotkey_id} <<<")
            
            success = await self.trigger_hotkey(hotkey_id)
            if success:
                print(f">>> VTS: Successfully changed background to '{background_name}' <<<")
            else:
                print(f">>> VTS: Failed to change background to '{background_name}' <<<")
            
            return success
            
        except Exception as e:
            print(f"background change failed: {e}")
            return False