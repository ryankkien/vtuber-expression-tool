import json
import asyncio
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from audio.speech_analyzer import SpeechAnalysis
from llm.expression_mapper import ExpressionMapper

# conditional imports - only import when needed
try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False


@dataclass
class VTSCommand:
    command_type: str
    parameters: Dict[str, Any]
    confidence: float


class DecisionEngine:
    def __init__(
        self, 
        model_type: str = "rule_based",
        model_name: str = "phi3:mini",
        device: str = "auto"
    ):
        self.model_type = model_type
        self.model_name = model_name
        
        if device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
        
        self.model = None
        self.tokenizer = None
        self.expression_mapper = ExpressionMapper()
        
        if model_type != "rule_based":
            try:
                self._initialize_model()
            except Exception as e:
                print(f">>> WARNING: Failed to initialize {model_type} model: {e} <<<")
                print(f">>> FALLBACK: Using rule-based decision making instead <<<")
                self.model_type = "rule_based"
        
        self.system_prompt = """Pick the correct expression file for the emotion.

Emotion -> File mappings:
- angry -> SignAngry.exp3.json
- sad -> EyesCry.exp3.json  
- happy -> EyesLove.exp3.json
- surprised -> SignShock.exp3.json

JSON format:
{
  "commands": [
    {
      "command_type": "expression_trigger",
      "parameters": {
        "expression_file": "EyesLove.exp3.json"
      },
      "confidence": 0.8
    }
  ]
}

IMPORTANT: Use ONLY the exact filenames listed above."""

    def _initialize_model(self):
        try:
            if self.model_type == "ollama":
                if not OLLAMA_AVAILABLE:
                    raise ImportError("ollama not available")
                self.client = ollama.Client()
            elif self.model_type == "transformers":
                if not TORCH_AVAILABLE:
                    raise ImportError("torch not available")
                # import transformers only when needed
                from transformers import AutoTokenizer, AutoModelForCausalLM
                self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
                self.model = AutoModelForCausalLM.from_pretrained(
                    self.model_name,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                    device_map=self.device,
                    trust_remote_code=True
                )
        except Exception as e:
            print(f"model initialization error: {e}")
    
    def _create_prompt(self, analysis: SpeechAnalysis, context: Dict = None) -> str:
        context = context or {}
        
        prompt = f"""EMOTION: {analysis.emotion}
TEXT: "{analysis.text}"

Response JSON:"""
        
        return prompt
    
    async def _generate_with_ollama(self, prompt: str) -> str:
        try:
            if not OLLAMA_AVAILABLE:
                raise ImportError("ollama not available")
            
            full_prompt = f"{self.system_prompt}\n\n{prompt}"
            print(f">>> LLM PROMPT TO {self.model_name}:")
            print(f"--- SYSTEM PROMPT ---")
            print(self.system_prompt[:200] + "..." if len(self.system_prompt) > 200 else self.system_prompt)
            print(f"--- USER PROMPT ---")
            print(prompt)
            print(f">>> SENDING TO OLLAMA...")
            
            response = await asyncio.to_thread(
                self.client.generate,
                model=self.model_name,
                prompt=full_prompt,
                stream=False
            )
            
            print(f">>> LLM RESPONSE FROM {self.model_name}:")
            print(response['response'])
            print(f">>> LLM GENERATION COMPLETE <<<")
            
            return response['response']
        except Exception as e:
            print(f">>> OLLAMA GENERATION ERROR: {e} <<<")
            print(f">>> FALLING BACK TO RULE-BASED <<<")
            return self._fallback_response(prompt)
    
    def _generate_with_transformers(self, prompt: str) -> str:
        try:
            if not TORCH_AVAILABLE:
                raise ImportError("torch not available")
            full_prompt = f"{self.system_prompt}\n\n{prompt}"
            inputs = self.tokenizer.encode(full_prompt, return_tensors="pt").to(self.device)
            
            with torch.no_grad():
                outputs = self.model.generate(
                    inputs,
                    max_new_tokens=200,
                    temperature=0.7,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id
                )
            
            response = self.tokenizer.decode(outputs[0][len(inputs[0]):], skip_special_tokens=True)
            return response
        except Exception as e:
            print(f"transformers generation error: {e}")
            return self._fallback_response(prompt)
    
    def _fallback_response(self, prompt: str) -> str:
        # intelligent fallback using expression mapper
        emotion = "neutral"
        if "happy" in prompt.lower() or "excited" in prompt.lower():
            emotion = "happy"
        elif "sad" in prompt.lower():
            emotion = "sad"
        elif "angry" in prompt.lower():
            emotion = "angry"
        elif "surprised" in prompt.lower():
            emotion = "surprised"
        
        fallback_command = self.expression_mapper.get_fallback_command(emotion)
        
        return json.dumps({
            "commands": [fallback_command],
            "reasoning": "fallback using expression mapper"
        })
    
    def _parse_response(self, response: str) -> List[VTSCommand]:
        try:
            # extract json from response
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1
            
            if start_idx == -1 or end_idx == 0:
                raise ValueError("no json found in response")
            
            json_str = response[start_idx:end_idx]
            data = json.loads(json_str)
            
            commands = []
            for cmd_data in data.get("commands", []):
                command_type = cmd_data.get("command_type", "expression_trigger")
                parameters = cmd_data.get("parameters", {})
                confidence = cmd_data.get("confidence", 0.5)
                
                # validate and fix expression files using rule-based mapping
                if command_type == "expression_trigger":
                    requested_file = parameters.get("expression_file", "")
                    print(f">>> LLM REQUESTED: {requested_file}")
                    
                    # map to correct filename using available expressions
                    correct_file = self._get_correct_expression_file(requested_file)
                    if correct_file != requested_file:
                        print(f">>> CORRECTED TO: {correct_file}")
                        parameters["expression_file"] = correct_file
                
                command = VTSCommand(
                    command_type=command_type,
                    parameters=parameters,
                    confidence=confidence
                )
                commands.append(command)
            
            return commands
        except Exception as e:
            print(f"response parsing error: {e}")
            return [VTSCommand(
                command_type="hotkey_trigger",
                parameters={"hotkey_id": "emotion_neutral", "item_instance_id": ""},
                confidence=0.3
            )]
    
    def _get_correct_expression_file(self, requested_file: str) -> str:
        """map any expression file request to the correct available file"""
        available_expressions = getattr(self.expression_mapper, 'available_expressions', [])
        
        # if the exact file exists, use it
        if requested_file in available_expressions:
            return requested_file
        
        # otherwise map based on emotion patterns in the filename
        requested_lower = requested_file.lower()
        
        for expr_file in available_expressions:
            expr_lower = expr_file.lower()
            
            # match cry/sad patterns
            if any(pattern in requested_lower for pattern in ['cry', 'sad', 'tear']):
                if 'cry' in expr_lower:
                    return expr_file
            
            # match love/happy patterns  
            elif any(pattern in requested_lower for pattern in ['love', 'happy', 'smile', 'joy']):
                if 'love' in expr_lower:
                    return expr_file
            
            # match angry patterns
            elif any(pattern in requested_lower for pattern in ['angry', 'mad', 'rage']):
                if 'angry' in expr_lower:
                    return expr_file
            
            # match shock/surprise patterns
            elif any(pattern in requested_lower for pattern in ['shock', 'surprise', 'wow']):
                if 'shock' in expr_lower:
                    return expr_file
        
        # fallback to first available expression
        return available_expressions[0] if available_expressions else requested_file
    
    def _generate_rule_based_commands(self, analysis: SpeechAnalysis) -> List[VTSCommand]:
        """reliable rule-based command generation using discovered expressions from VTS API"""
        emotion = analysis.emotion
        confidence = analysis.emotion_confidence
        text = analysis.text.lower()
        
        print(f">>> DECISION ENGINE: Processing emotion '{emotion}' with confidence {confidence:.2f} <<<")
        print(f">>> DECISION ENGINE: Available expressions: {getattr(self.expression_mapper, 'available_expressions', 'not discovered yet')} <<<")
        
        commands = []
        
        # check for background change request first
        if hasattr(analysis, 'background_change') and analysis.background_change:
            print(f">>> DECISION ENGINE: Background change requested: {analysis.background_change} <<<")
            commands.append(VTSCommand(
                command_type="background_change",
                parameters={
                    "background": analysis.background_change,
                    "text_context": text[:50]
                },
                confidence=0.8
            ))
        
        # handle "none" emotion - skip expression triggering
        if emotion == 'none':
            print(f">>> DECISION ENGINE: 'none' emotion detected - no expression will be triggered <<<")
            if not commands:  # only add no-op if no background change
                commands.append(VTSCommand(
                    command_type="no_action",
                    parameters={"reason": "none emotion requested"},
                    confidence=confidence
                ))
            return commands
        
        # enhance confidence based on content keywords
        original_confidence = confidence
        if any(word in text for word in ['excited', 'amazing', 'awesome', 'love', 'great', 'fantastic']):
            if emotion in ['happy', 'excited']:
                confidence = min(confidence + 0.3, 1.0)
                print(f">>> DECISION ENGINE: Boosted confidence for happy/excited emotion: {original_confidence:.2f} -> {confidence:.2f} <<<")
        elif any(word in text for word in ['sad', 'cry', 'disappointed', 'depressed', 'awful']):
            if emotion == 'sad':
                confidence = min(confidence + 0.3, 1.0)
                print(f">>> DECISION ENGINE: Boosted confidence for sad emotion: {original_confidence:.2f} -> {confidence:.2f} <<<")
        elif any(word in text for word in ['angry', 'mad', 'frustrated', 'pissed', 'fuck', 'rage']):
            if emotion == 'angry':
                confidence = min(confidence + 0.3, 1.0)
                print(f">>> DECISION ENGINE: Boosted confidence for angry emotion: {original_confidence:.2f} -> {confidence:.2f} <<<")
        elif any(word in text for word in ['wow', 'omg', 'incredible', 'amazing', 'shocking', 'whoa']):
            if emotion == 'surprised':
                confidence = min(confidence + 0.3, 1.0)
                print(f">>> DECISION ENGINE: Boosted confidence for surprised emotion: {original_confidence:.2f} -> {confidence:.2f} <<<")
        
        # use discovered expressions from VTS API instead of hardcoded mappings
        available_expressions = getattr(self.expression_mapper, 'available_expressions', [])
        
        # dynamic emotion mapping based on actually available expressions
        emotion_to_patterns = {
            'happy': ['love', 'smile', 'joy'],
            'excited': ['love', 'smile', 'excited'],
            'sad': ['cry', 'tear', 'sad'],
            'angry': ['angry', 'mad', 'rage'],
            'surprised': ['shock', 'surprise', 'wow'],
            'confused': ['shock', 'think', 'question'],
            'neutral': ['love', 'smile', 'neutral'],  # fallback to positive
            'none': []  # no expression should be triggered
        }
        
        # find best matching expression from actually available ones
        best_match = None
        matched_pattern = None
        
        if emotion in emotion_to_patterns:
            patterns = emotion_to_patterns[emotion]
            print(f">>> DECISION ENGINE: Searching patterns {patterns} for emotion '{emotion}' <<<")
            
            for pattern in patterns:
                for expr_file in available_expressions:
                    if pattern.lower() in expr_file.lower():
                        best_match = expr_file
                        matched_pattern = pattern
                        print(f">>> DECISION ENGINE: Found match: '{expr_file}' for pattern '{pattern}' <<<")
                        break
                if best_match:
                    break
        
        # fallback to first available expression if no match found
        if not best_match and available_expressions:
            best_match = available_expressions[0]
            matched_pattern = "fallback"
            print(f">>> DECISION ENGINE: Using fallback expression: {best_match} <<<")
        
        if not best_match:
            print(f">>> DECISION ENGINE: No expressions available! Check VTS connection <<<")
            # return neutral command as absolute fallback
            return [VTSCommand(
                command_type="expression_trigger",
                parameters={"emotion": "neutral"},
                confidence=0.1
            )]
        
        # ensure minimum confidence for expression triggering
        if confidence < 0.25:
            confidence = 0.25  # minimum viable confidence
            print(f">>> DECISION ENGINE: Applied minimum confidence threshold: {confidence:.2f} <<<")
        
        # create expression command using discovered expression
        expression_command = VTSCommand(
            command_type="expression_trigger",
            parameters={
                "emotion": emotion,
                "expression_file": best_match,
                "matched_pattern": matched_pattern,
                "original_emotion": emotion,
                "text_context": text[:50]  # include text context for debugging
            },
            confidence=confidence
        )
        
        commands.append(expression_command)
        print(f">>> DECISION ENGINE: Generated command for expression '{best_match}' with confidence {expression_command.confidence:.2f} <<<")
        return commands

    async def generate_commands(
        self, 
        analysis: SpeechAnalysis, 
        context: Dict = None
    ) -> List[VTSCommand]:
        
        if self.model_type == "rule_based":
            return self._generate_rule_based_commands(analysis)
        
        # llm-based generation for other model types
        prompt = self._create_prompt(analysis, context)
        
        if self.model_type == "ollama":
            response = await self._generate_with_ollama(prompt)
        else:
            response = await asyncio.to_thread(self._generate_with_transformers, prompt)
        
        commands = self._parse_response(response)
        return commands
    
    async def update_from_vts(self, vts_client):
        """update available expressions from vtubestudio"""
        await self.expression_mapper.update_from_vts(vts_client)
    
    def update_context(self, context: Dict):
        # update persistent context for better decision making
        pass