# VTuber Expression Tool - Setup Guide

🚀 **Complete installation and configuration guide for the VTuber Expression Tool**

This guide will walk you through setting up the VTuber Expression Tool from scratch, including all dependencies, VTube Studio configuration, and optimization tips.

## 📋 Prerequisites

### System Requirements
- **Operating System**: Windows 10/11, macOS 10.14+, or Linux
- **Python**: 3.8 or higher
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: 2GB free space (for models and logs)
- **Microphone**: Any USB or built-in microphone

### Required Software
- **VTube Studio**: Download from [Steam](https://store.steampowered.com/app/1325860/VTube_Studio/) or [DenchiSoft](https://denchisoft.com/)
- **Python**: Download from [python.org](https://www.python.org/downloads/)
- **Git**: Download from [git-scm.com](https://git-scm.com/downloads) (optional)

## 🔧 Installation Steps

### Step 1: Install Python

1. **Download Python 3.8+** from [python.org](https://www.python.org/downloads/)
2. **During installation**, make sure to:
   - ✅ Check "Add Python to PATH"
   - ✅ Check "Install pip"
3. **Verify installation**:
   ```bash
   python --version
   pip --version
   ```

### Step 2: Download the Project

**Option A: Using Git (Recommended)**
```bash
git clone https://github.com/yourusername/vtuber-expression-tool.git
cd vtuber-expression-tool
```

**Option B: Download ZIP**
1. Download the ZIP file from GitHub
2. Extract to your preferred location
3. Open terminal/command prompt in the extracted folder

### Step 3: Install Python Dependencies

```bash
# Install all required packages
pip install -r requirements.txt

# If you encounter permission issues on Windows:
pip install --user -r requirements.txt

# If you encounter issues on macOS/Linux:
pip3 install -r requirements.txt
```

**Required packages include**:
- `whisper` - Speech recognition
- `numpy` - Audio processing
- `librosa` - Audio feature extraction
- `websockets` - VTube Studio communication
- `asyncio` - Asynchronous processing
- `ollama` - Local LLM integration (optional)

### Step 4: Install Ollama (Optional but Recommended)

Ollama provides enhanced AI-driven emotion mapping:

1. **Download Ollama** from [ollama.ai](https://ollama.ai)
2. **Install** following the platform-specific instructions
3. **Download the recommended model**:
   ```bash
   ollama pull qwen2.5:0.5b
   ```
4. **Verify installation**:
   ```bash
   ollama list
   ```

**Alternative models** (if qwen2.5:0.5b is too large):
```bash
# Even smaller model (faster but less accurate)
ollama pull qwen2:0.5b-instruct

# Larger model (more accurate but slower)
ollama pull qwen2.5:1.5b
```

## 🎮 VTube Studio Configuration

### Step 1: Enable API Access

1. **Open VTube Studio**
2. **Go to Settings** (gear icon)
3. **Navigate to "General"** tab
4. **Enable "Allow Plugin API access"**
5. **Note the port number** (default: 8001)

### Step 2: Create Expression Hotkeys

For optimal experience, create hotkeys for common emotions:

1. **Go to VTube Studio Settings**
2. **Click "Hotkeys"** tab
3. **Create hotkeys** for each emotion:

| Hotkey ID | Action | Expression File |
|-----------|--------|----------------|
| `emotion_happy` | Trigger Expression | Your happy expression |
| `emotion_sad` | Trigger Expression | Your sad expression |
| `emotion_angry` | Trigger Expression | Your angry expression |
| `emotion_surprised` | Trigger Expression | Your surprised expression |
| `emotion_neutral` | Trigger Expression | Your neutral expression |

### Step 3: Set Up Background Scenes (Optional)

For background changing features:

1. **Create hotkeys** for scene changes:
   - `background_beach` → Beach scene
   - `background_room` → Room scene  
   - `background_office` → Office scene
   - `background_park` → Park scene

2. **Configure each hotkey** to change background/scene in VTube Studio

## 🎤 Audio Setup

### Step 1: Test Your Microphone

```bash
# List available audio devices
python tools/audio_test.py devices

# Test microphone levels (use device ID from previous command)
python tools/audio_test.py levels [device_id]

# Test speech recognition
python tools/audio_test.py speech
```

### Step 2: Configure Audio Settings

Edit `config/settings.json`:

```json
{
  "audio": {
    "sample_rate": 16000,
    "device": null,
    "vad_mode": 3,
    "chunk_duration": 0.5,
    "silence_threshold": 0.01
  },
  "model": {
    "type": "ollama",
    "name": "qwen2.5:0.5b"
  }
}
```

**Audio Settings Explained**:
- `sample_rate`: Audio quality (16000 recommended)
- `device`: Microphone device ID (null = default)
- `vad_mode`: Voice activity detection (1-3, higher = more sensitive)
- `chunk_duration`: Audio processing chunk size in seconds
- `silence_threshold`: Minimum audio level to process

## 🚀 First Run

### Step 1: Test VTube Studio Connection

```bash
python tools/vts_test.py connect
```

Expected output:
```
✅ Connected to VTube Studio
✅ Authentication successful
✅ Found X expressions
✅ Found Y hotkeys
```

### Step 2: Run the Main Application

```bash
python src/main.py
```

### Step 3: Authorize the Plugin

1. **VTube Studio will show** a plugin authorization request
2. **Click "Allow"** to authorize the connection
3. **The tool will start** processing audio automatically

## 🎯 Testing & Validation

### Test Expression Triggers

Speak the following phrases to test emotion detection:

1. **Happy**: "I'm so happy and excited!"
2. **Sad**: "I feel really sad and disappointed"
3. **Angry**: "I'm so angry and frustrated!"
4. **Surprised**: "Wow, that's really shocking!"
5. **Neutral**: "No expression please"

### Test Background Changes

Try these background change commands:

1. "Let's go to the beach"
2. "Move to my room"
3. "Switch to the office"
4. "Take me to the park"

### Check Session Logging

After speaking, check the `logs/` directory for:
- `session_YYYYMMDD_HHMMSS.json` - Full session log
- `subtitles_YYYYMMDD_HHMMSS.srt` - SRT subtitle file
- `transcript_YYYYMMDD_HHMMSS.txt` - Plain text transcript

## ⚙️ Advanced Configuration

### Custom Expression Mappings

Edit `config/expressions.json`:

```json
{
  "emotion_mappings": {
    "happy": {
      "hotkey_id": "emotion_happy",
      "confidence_threshold": 0.4,
      "description": "Happy expression mapping"
    },
    "sad": {
      "expression_file": "EyesCry.exp3.json",
      "confidence_threshold": 0.5,
      "description": "Direct expression file trigger"
    }
  },
  "content_mappings": {
    "gaming": {
      "scene_id": "gaming_scene",
      "expressions": {
        "victory": "gaming_victory",
        "defeat": "gaming_defeat"
      }
    }
  }
}
```

### Model Configuration

For different performance/accuracy trade-offs:

```json
{
  "model": {
    "type": "ollama",
    "name": "qwen2.5:0.5b",
    "device": "auto"
  }
}
```

**Model Options**:
- `qwen2.5:0.5b` - Balanced (recommended)
- `qwen2:0.5b-instruct` - Faster, less accurate
- `phi3:mini` - Alternative model
- `rule_based` - No LLM, rule-based only

### Audio Optimization

For better performance:

```json
{
  "audio": {
    "sample_rate": 16000,
    "chunk_duration": 0.3,
    "vad_mode": 2,
    "process_in_background": false
  }
}
```

**Performance Tips**:
- Lower `chunk_duration` = faster response, more CPU usage
- Higher `vad_mode` = more sensitive to quiet speech
- `process_in_background: false` = more reliable but blocking

## 🐛 Troubleshooting

### Common Issues

**🔴 "Connection failed" to VTube Studio**
- ✅ Make sure VTube Studio is running
- ✅ Check API access is enabled in VTS settings
- ✅ Verify port 8001 is not blocked by firewall
- ✅ Try restarting both applications

**🔴 "No microphone detected"**
- ✅ Run `python tools/audio_test.py devices`
- ✅ Check Windows/macOS microphone permissions
- ✅ Try a different USB port for USB microphones
- ✅ Update audio drivers

**🔴 "Ollama not available"**
- ✅ Install Ollama from [ollama.ai](https://ollama.ai)
- ✅ Run `ollama pull qwen2.5:0.5b`
- ✅ Make sure Ollama service is running
- ✅ The tool will fallback to rule-based mode if Ollama fails

**🔴 "Expressions not triggering"**
- ✅ Verify hotkey setup in VTube Studio
- ✅ Check expression files exist in your model
- ✅ Test hotkeys manually in VTube Studio first
- ✅ Increase confidence threshold in config

**🔴 "High CPU usage"**
- ✅ Use smaller model: `qwen2:0.5b-instruct`
- ✅ Increase `chunk_duration` to 0.8-1.0
- ✅ Lower `sample_rate` to 8000 (lower quality)
- ✅ Set `process_in_background: true`

### Performance Optimization

**For Low-End Systems**:
```json
{
  "audio": {
    "sample_rate": 8000,
    "chunk_duration": 1.0,
    "vad_mode": 1
  },
  "model": {
    "type": "rule_based"
  }
}
```

**For High-End Systems**:
```json
{
  "audio": {
    "sample_rate": 22050,
    "chunk_duration": 0.2,
    "vad_mode": 3
  },
  "model": {
    "type": "ollama",
    "name": "qwen2.5:1.5b"
  }
}
```

## 📊 Usage Analytics

The tool automatically tracks:
- **Expression triggers** per session
- **Emotion detection accuracy** 
- **Speech recognition quality**
- **Background change requests**
- **System performance metrics**

View logs in:
- `logs/session_YYYYMMDD_HHMMSS.json`
- Real-time console output
- Generated subtitle files

## 🆘 Getting Help

**GitHub Issues**: [Report bugs or request features](https://github.com/yourusername/vtuber-expression-tool/issues)

**Common Solutions**:
1. Check the troubleshooting section above
2. Review console output for error messages
3. Test individual components using the tools in `tools/`
4. Join our community discussions for tips and tricks

## 🔄 Updates

**Keep your installation updated**:
```bash
git pull origin main
pip install -r requirements.txt --upgrade
```

**Check for new models**:
```bash
ollama list
ollama pull qwen2.5:0.5b  # Re-download if updated
```

---

🎉 **Congratulations!** You should now have a fully functional VTuber Expression Tool. Happy streaming!

For additional help, check the main [README.md](README.md) or create an issue on GitHub.