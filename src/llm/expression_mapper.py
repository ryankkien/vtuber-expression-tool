import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

# add src to path for imports
sys.path.append(str(Path(__file__).parent.parent))
from vts.client import VTubeStudioClient


class ExpressionMapper:
    def __init__(self, config_path: str = "config/expressions.json"):
        self.config_path = Path(config_path)
        self.expressions = {}
        self.available_hotkeys = []
        self.load_config()
    
    def load_config(self):
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                self.expressions = json.load(f)
    
    async def update_from_vts(self, vts_client: VTubeStudioClient):
        """dynamically discover available expressions, hotkeys, and parameters from vtubestudio"""
        try:
            print("discovering vtubestudio capabilities...")
            
            # get available hotkeys
            hotkeys = await vts_client.get_hotkeys()
            self.available_hotkeys = [h.get('hotkeyID', '') for h in hotkeys]
            print(f"found {len(self.available_hotkeys)} hotkeys")
            
            # get available expressions
            expressions = await vts_client.get_expressions()
            self.available_expressions = [e.get('file', '') for e in expressions]
            print(f"found {len(self.available_expressions)} expressions")
            
            # get model parameters
            parameters = await vts_client.get_model_parameters()
            self.available_parameters = [p.get('name', '') for p in parameters]
            print(f"found {len(self.available_parameters)} parameters")
            
            # auto-map standard emotions if hotkeys exist
            standard_emotions = ['happy', 'sad', 'angry', 'surprised', 'neutral', 'confused', 'excited']
            for emotion in standard_emotions:
                hotkey_id = f"emotion_{emotion}"
                if hotkey_id in self.available_hotkeys:
                    if emotion not in self.expressions.get('emotion_mappings', {}):
                        self.expressions.setdefault('emotion_mappings', {})[emotion] = {
                            "hotkey_id": hotkey_id,
                            "confidence_threshold": 0.4,
                            "description": f"auto-discovered {emotion} expression"
                        }
            
            # look for common expression patterns  
            common_patterns = {
                'smile': 'happy',
                'laugh': 'happy', 
                'love': 'happy',
                'cry': 'sad',
                'frown': 'sad',
                'shock': 'surprised',
                'surprise': 'surprised',
                'think': 'confused',
                'angry': 'angry',
                'mad': 'angry'
            }
            
            for expression_file in self.available_expressions:
                expr_lower = expression_file.lower()
                for pattern, emotion in common_patterns.items():
                    if pattern in expr_lower:
                        if emotion not in self.expressions.get('emotion_mappings', {}):
                            self.expressions.setdefault('emotion_mappings', {})[emotion] = {
                                "expression_file": expression_file,
                                "confidence_threshold": 0.5,
                                "description": f"auto-mapped from expression: {expression_file}"
                            }
                        break
            
            self.save_discovered_config()
            
        except Exception as e:
            print(f"failed to update from vts: {e}")
    
    def save_discovered_config(self):
        """save auto-discovered mappings to config file"""
        try:
            discovery_file = self.config_path.parent / "discovered_expressions.json"
            with open(discovery_file, 'w') as f:
                json.dump({
                    "available_hotkeys": self.available_hotkeys,
                    "available_expressions": getattr(self, 'available_expressions', []),
                    "available_parameters": getattr(self, 'available_parameters', []),
                    "auto_mappings": self.expressions
                }, f, indent=2)
            print(f"saved discovered expressions to {discovery_file}")
        except Exception as e:
            print(f"failed to save discovered config: {e}")
    
    def get_system_prompt_context(self) -> str:
        """generate dynamic context for llm based on available expressions"""
        context = ""
        
        # show actual available expressions first
        if hasattr(self, 'available_expressions') and self.available_expressions:
            context += "AVAILABLE EXPRESSION FILES (choose from these only):\n"
            for expr_file in self.available_expressions:
                # suggest emotion mapping based on filename
                emotion_hint = ""
                if 'cry' in expr_file.lower():
                    emotion_hint = " <- USE FOR: sad/cry/disappointed"
                elif 'love' in expr_file.lower():
                    emotion_hint = " <- USE FOR: happy/excited/love"
                elif 'angry' in expr_file.lower():
                    emotion_hint = " <- USE FOR: angry/mad/frustrated"
                elif 'shock' in expr_file.lower():
                    emotion_hint = " <- USE FOR: surprised/shocked/wow"
                
                context += f"- {expr_file}{emotion_hint}\n"
            context += "\n"
        
        # for LLM, keep it simple - just the expression files
        
        return context
    
    def validate_command(self, command_type: str, parameters: Dict) -> bool:
        """validate if a command is actually available"""
        if command_type == "hotkey_trigger":
            hotkey_id = parameters.get("hotkey_id", "")
            return hotkey_id in self.available_hotkeys or any(
                hotkey_id in str(mapping) for mapping in self.expressions.values() if isinstance(mapping, dict)
            )
        return True
    
    def get_fallback_command(self, emotion: str) -> Dict:
        """provide fallback command when llm fails"""
        emotion_map = self.expressions.get('emotion_mappings', {})
        
        if emotion in emotion_map:
            return {
                "command_type": "hotkey_trigger",
                "parameters": {
                    "hotkey_id": emotion_map[emotion]['hotkey_id'],
                    "item_instance_id": ""
                },
                "confidence": 0.5
            }
        
        # ultimate fallback
        return {
            "command_type": "hotkey_trigger", 
            "parameters": {
                "hotkey_id": "emotion_neutral",
                "item_instance_id": ""
            },
            "confidence": 0.3
        }