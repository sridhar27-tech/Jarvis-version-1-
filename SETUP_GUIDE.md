# JARVIS AI Assistant - Complete Setup Guide

This guide will walk you through setting up JARVIS from scratch on Windows.

## 📋 Prerequisites Checklist

Before starting, ensure you have:

- [ ] Python 3.8 or higher installed
- [ ] Node.js 18 or higher installed
- [ ] Git installed
- [ ] Microphone connected (for voice features)
- [ ] At least 4GB free disk space (for Ollama models)

## 🚀 Step-by-Step Installation

### Step 1: Install Ollama

1. Visit [https://ollama.com/download](https://ollama.com/download)
2. Download the Windows installer
3. Run the installer and follow the prompts
4. Open Command Prompt and verify installation:
   ```bash
   ollama --version
   ```

### Step 2: Download AI Model

Pull the Llama 3 model (this will take 5-10 minutes):

```bash
ollama pull llama3
```

**Alternative**: If llama3 is unavailable, use mistral:
```bash
ollama pull mistral
```

### Step 3: Setup Python Backend

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   ```

3. Activate the virtual environment:
   ```bash
   venv\Scripts\activate
   ```

4. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

   **Note**: If PyAudio installation fails, download the wheel file for your Python version from:
   [https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio)
   
   Then install it with:
   ```bash
   pip install PyAudio‑0.2.11‑cp310‑cp310‑win_amd64.whl
   ```

### Step 4: Setup Desktop Application

1. Navigate to the desktop directory:
   ```bash
   cd ..\desktop
   ```

2. Install Node.js dependencies:
   ```bash
   npm install
   ```

   This will take 2-3 minutes.

### Step 5: Setup CLI (Optional)

The CLI is standalone and uses the backend server. No additional setup required!

## 🎮 Running JARVIS

### Option 1: Using Batch Scripts (Easiest)

1. **Start Backend**:
   - Double-click `start_backend.bat`
   - Wait for "Application startup complete" message

2. **Start Desktop App**:
   - Double-click `start_desktop.bat`
   - The desktop app will open automatically

### Option 2: Manual Start

**Terminal 1 - Backend**:
```bash
cd backend
python main.py
```

**Terminal 2 - Desktop**:
```bash
cd desktop
npm run dev
```

**Terminal 3 - CLI** (optional):
```bash
python cli/jarvis_cli.py chat
```

## 🎯 First-Time Usage

### Testing Voice Input

1. When prompted for microphone permissions, click "Allow"
2. Click the microphone button in the desktop app
3. Speak clearly: "Hello JARVIS"
4. Wait for the response

### Testing Text Chat

1. Type in the input box: "What time is it?"
2. Press Enter or click the send button
3. JARVIS will respond immediately

### CLI Commands

```bash
# Interactive chat
python cli/jarvis_cli.py chat

# Ask a single question
python cli/jarvis_cli.py ask "What is artificial intelligence?"

# Voice mode
python cli/jarvis_cli.py voice

# View history
python cli/jarvis_cli.py history

# Clear history
python cli/jarvis_cli.py clear

# Check status
python cli/jarvis_cli.py status
```

## 🔧 Troubleshooting

### Backend Won't Start

**Problem**: "ModuleNotFoundError: No module named 'fastapi'"

**Solution**: 
```bash
cd backend
venv\Scripts\activate
pip install -r requirements.txt
```

### Ollama Connection Failed

**Problem**: "Failed to connect to Ollama"

**Solution**:
1. Check if Ollama is running: `ollama list`
2. If not, start it: `ollama serve`
3. Verify model is installed: `ollama list`

### Voice Recognition Not Working

**Problem**: "Could not understand audio"

**Solutions**:
1. Check microphone is plugged in and working
2. Increase microphone volume in Windows settings
3. Speak closer to the microphone
4. Ensure no background noise
5. Check microphone permissions in Windows Settings > Privacy

### Desktop App Shows "Disconnected"

**Problem**: Status bar shows red "Disconnected"

**Solution**:
1. Ensure backend is running on port 8000
2. Check no firewall is blocking localhost connections
3. Restart both backend and desktop app

### PyAudio Installation Error

**Problem**: "error: Microsoft Visual C++ 14.0 is required"

**Solution**:
Download and install precompiled PyAudio wheel:
1. Visit: https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
2. Download the .whl file matching your Python version and architecture
3. Install: `pip install downloaded_file.whl`

## 🎨 Customization

### Change AI Model

Edit `backend/config.py`:
```python
OLLAMA_MODEL: str = "mistral"  # or any other model
```

### Adjust Voice Settings

Edit `backend/config.py`:
```python
VOICE_RATE: int = 200  # Faster speech
VOICE_VOLUME: float = 1.0  # Louder volume
```

### Change Server Port

Edit `backend/config.py`:
```python
PORT: int = 8080  # Different port
```

Also update `desktop/electron/main.js`:
```javascript
const BACKEND_PORT = 8080;
```

## 📊 System Requirements

**Minimum**:
- CPU: Intel Core i3 or equivalent
- RAM: 4GB
- Storage: 5GB free space
- OS: Windows 10 or later

**Recommended**:
- CPU: Intel Core i5 or better
- RAM: 8GB or more
- Storage: 10GB free space (for multiple models)
- OS: Windows 11

## 🔐 Privacy & Security

- **All data stays local**: No cloud services required
- **No API keys needed**: Uses local Ollama
- **Conversation history**: Stored in `~/.jarvis/memory.json`
- **To clear all data**: Delete `~/.jarvis` folder

## 📚 Next Steps

1. ✅ Complete setup and test all features
2. 📖 Read the main README.md for feature details
3. 🧪 Experiment with different queries
4. 🔧 Customize settings to your preference
5. 🌟 Star the repository if you found it helpful!

## 🆘 Still Need Help?

If you encounter issues not covered here:

1. Check the main README.md
2. Review CHANGELOG.md for known issues
3. Ensure all prerequisites are properly installed
4. Check Ollama logs: Look in Ollama installation directory
5. Check JARVIS logs: Console output from backend

## 🎉 You're Ready!

Once everything is set up, you have a fully functional AI assistant that:
- ✅ Runs completely offline
- ✅ Responds to voice commands
- ✅ Has a beautiful desktop interface
- ✅ Works from the command line
- ✅ Maintains conversation history
- ✅ Can search the web

Enjoy your personal JARVIS! 🤖
