# VTuber Expression Tool

🎭 **Automated expression and scene management for VTubers using voice analysis and AI-driven emotion detection**

Transform your VTuber streams with real-time emotion recognition that automatically triggers expressions, changes backgrounds, and logs everything for content creation!

## ✨ Features

### 🎭 **Real-Time Expression Control**
- **AI-Powered Emotion Detection**: Advanced emotion recognition from both speech content and audio characteristics
- **Smart Expression Mapping**: Automatically triggers appropriate VTube Studio expressions based on detected emotions
- **Smooth Expression Transitions**: Clears previous expressions before switching to new ones for seamless visual flow
- **LLM-Aware Decision Making**: Uses local AI models (Ollama/Qwen2.5) to make intelligent expression choices based on actual available VTube Studio expressions

### 🎤 **Advanced Speech Processing**
- **High-Quality Transcription**: Real-time speech-to-text using OpenAI Whisper models
- **Multi-Language Support**: Built-in support for multiple languages with English optimization
- **Audio Feature Analysis**: Analyzes pitch, energy, and spectral features for enhanced emotion detection
- **"None" Emotion Support**: Smart detection when you want to stay neutral (e.g., "no expression", "stay still")

### 🌅 **Dynamic Background Changes**
- **Voice-Activated Scene Switching**: Change backgrounds with natural commands like "let's go to the beach" or "move to my room"
- **Pattern Recognition**: Intelligent parsing of location requests from speech
- **VTube Studio Integration**: Seamless background changes using VTS hotkey system
- **Multiple Scene Support**: Beach, room, office, park, space, city, forest, studio scenes and more

### 📝 **Comprehensive Session Logging**
- **Real-Time Transcription Logging**: Captures all speech for later review and content creation
- **Multiple Export Formats**: Generate subtitles in SRT, WebVTT, and plain text formats
- **Expression Activity Logs**: Track which expressions were triggered and when
- **Session Analytics**: Detailed logs of emotions, confidence levels, and system performance
- **Content Creator Ready**: Perfect for creating captions, highlight reels, and content analysis

### 🔧 **Technical Excellence**
- **Local AI Processing**: No cloud dependencies - everything runs on your machine
- **Low Latency**: Optimized for real-time streaming with minimal delay (<200ms speech to expression)
- **VTube Studio API Integration**: Full compatibility with VTube Studio's WebSocket API
- **Robust Error Handling**: Auto-reconnection and fallback systems for reliability
- **Extensible Architecture**: Easy to add new emotions, expressions, and features

## 🚀 Quick Start

### Prerequisites

- **VTube Studio** installed and running
- **Python 3.8+**
- **Microphone** for audio input
- **Ollama** (optional, for enhanced LLM features)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/vtuber-expression-tool.git
   cd vtuber-expression-tool
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install local LLM** (optional but recommended):
   ```bash
   # Install Ollama from https://ollama.ai
   ollama pull qwen2.5:0.5b
   ```

4. **Setup VTube Studio**
   - Enable "Allow Plugin API access" in VTube Studio settings
   - Default port: 8001 (configurable)

5. **Run the application**
   ```bash
   python src/main.py
   ```

6. **Authorize in VTube Studio**
   - The tool will request permission to connect
   - Accept the plugin authorization in VTube Studio

## 🎮 Usage

### Basic Commands

- **Express emotions naturally**: "I'm so happy!" → Triggers happy expression
- **Change backgrounds**: "Let's go to the beach" → Switches to beach scene  
- **Stay neutral**: "No expression" → Maintains current state
- **Mixed content**: Automatically detects emotions in longer speech

### Expression Mapping

The tool automatically maps emotions to your available VTube Studio expressions:

| Emotion | Typical Expression Files |
|---------|-------------------------|
| Happy/Excited | EyesLove.exp3.json |
| Sad/Crying | EyesCry.exp3.json |
| Angry/Mad | SignAngry.exp3.json |
| Surprised/Shocked | SignShock.exp3.json |

### Background Commands

Natural language commands for scene changes:
- "Let's go to the beach" / "Take me to the ocean"
- "Move to my room" / "Go to the bedroom"  
- "Switch to the office" / "Change to workspace"
- "Head to the park" / "Visit the garden"

## 📊 Session Logging & Subtitles

### Real-Time Transcription
- All speech is transcribed and logged automatically
- Timestamps and confidence scores included
- Expression triggers and background changes tracked

### Export Options
```bash
# Export as SRT subtitles
session_logs/subtitles_20240101_120000.srt

# Export as WebVTT 
session_logs/subtitles_20240101_120000.vtt

# Export as plain text
session_logs/subtitles_20240101_120000.txt
```

### Session Analytics
- Emotion frequency analysis
- Expression usage statistics  
- Speech-to-emotion accuracy metrics
- System performance logs

## 🧪 Testing Tools

### Audio Testing
```bash
# List audio devices
python tools/audio_test.py devices

# Test microphone levels
python tools/audio_test.py levels

# Test speech recognition
python tools/audio_test.py speech

# Test emotion detection
python tools/audio_test.py emotion
```

### VTube Studio Testing
```bash
# Test connection
python tools/vts_test.py connect

# Run all tests
python tools/vts_test.py full

# Interactive mode
python tools/vts_test.py interactive
```

## Configuration

### Audio Settings (`config/settings.json`)
```json
{
  "audio": {
    "sample_rate": 16000,
    "device": null,
    "vad_mode": 3
  }
}
```

### Expression Mappings (`config/expressions.json`)
```json
{
  "emotion_mappings": {
    "happy": {
      "hotkey_id": "emotion_happy",
      "confidence_threshold": 0.4
    }
  }
}
```

## Usage

### Basic Operation
1. Start VTube Studio with API enabled
2. Run the expression tool
3. Approve plugin authentication in VTube Studio
4. Start speaking - expressions will change automatically

### Testing Tools

**Audio Testing**:
```bash
# List audio devices
python tools/audio_test.py devices

# Test microphone levels
python tools/audio_test.py levels [device_id]

# Test speech recognition
python tools/audio_test.py speech [device_id]

# Test emotion detection
python tools/audio_test.py emotion
```

**VTube Studio Testing**:
```bash
# Test connection
python tools/vts_test.py connect

# Run all tests
python tools/vts_test.py full

# Interactive mode
python tools/vts_test.py interactive
```

## Expression Setup

1. **In VTube Studio**:
   - Create hotkeys for each emotion (emotion_happy, emotion_sad, etc.)
   - Set up expressions/animations for each hotkey
   - Configure scenes for different content types

2. **In Expression Tool**:
   - Update `config/expressions.json` with your hotkey IDs
   - Adjust confidence thresholds
   - Set up content-based mappings

## Troubleshooting

**Connection Issues**:
- Ensure VTube Studio API is enabled
- Check port configuration (default: 8001)
- Approve plugin in VTube Studio when prompted

**Audio Issues**:
- Run `python tools/audio_test.py devices` to find correct device
- Adjust VAD sensitivity in settings
- Check microphone permissions

**Model Issues**:
- Ensure Ollama is running (if using Ollama)
- Check model download status
- Try different model sizes for performance

## Architecture

```
Audio Input → VAD → Speech Recognition → Emotion Analysis → LLM Mapping → VTS Commands
     ↓              ↓                    ↓                     ↓                ↓
  Microphone   Filter Silence     Text + Emotions     JSON Commands   Expression Change
```

## Development

**Run tests**:
```bash
pytest tests/
```

**Code formatting**:
```bash
black src/
isort src/
```

## License

MIT License - see LICENSE file for details.