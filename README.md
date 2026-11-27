# JARVIS - AI Assistant v1.0.0

A powerful JARVIS-like AI assistant with voice interaction, desktop app, and CLI interface. Built with Ollama (Llama 3), FastAPI, Electron, and React.

## 🎯 Features

- **Local AI Brain**: Powered by Ollama with Llama 3 (no API keys required)
- **Voice Interaction**: Speech recognition and text-to-speech
- **Desktop App**: Beautiful dark Iron Man themed Electron interface
- **CLI Interface**: Terminal-based interaction with Click
- **Conversation Memory**: Persistent conversation history
- **Extensible Skills**: Time, greetings, web search, and more

## 📋 Prerequisites

1. **Python 3.8+**: Download from [python.org](https://python.org)
2. **Node.js 18+**: Download from [nodejs.org](https://nodejs.org)
3. **Ollama**: Download and install from [ollama.com](https://ollama.com)

## 🚀 Setup Instructions

### Step 1: Install Ollama and Pull Model

```bash
# Install Ollama from https://ollama.com/download

# After installation, pull the Llama 3 model
ollama pull llama3

# Alternative: If llama3 is unavailable, use mistral
ollama pull mistral
```

### Step 2: Setup Backend

```bash
cd backend

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Setup Desktop App

```bash
cd desktop

# Install dependencies
npm install
```

### Step 4: Setup CLI (Optional)

```bash
cd cli

# Install in development mode
pip install -e .
```

## 🎮 Usage

### Running the Backend Server

```bash
cd backend
python main.py
```

The server will start on `http://localhost:8000`

### Running the Desktop App

```bash
cd desktop

# Development mode
npm run dev

# Production build
npm run build
npm run start
```

### Using the CLI

```bash
# Interactive chat mode
python cli/jarvis_cli.py chat

# Ask a single question
python cli/jarvis_cli.py ask "What time is it?"

# Voice interaction
python cli/jarvis_cli.py voice

# View conversation history
python cli/jarvis_cli.py history

# Clear history
python cli/jarvis_cli.py clear

# Check status
python cli/jarvis_cli.py status
```

## 🏗️ Project Structure

```
jarvis/
├── backend/              # FastAPI backend server
│   ├── main.py          # Application entry point
│   ├── config.py        # Configuration settings
│   ├── requirements.txt # Python dependencies
│   ├── core/            # Core functionality
│   │   ├── brain.py     # Ollama LLM integration
│   │   ├── memory.py    # Conversation history
│   │   ├── voice.py     # Voice I/O engine
│   │   └── skills/      # Extensible skills system
│   └── api/             # API routes and schemas
├── desktop/             # Electron + React desktop app
│   ├── electron/        # Electron main process
│   └── renderer/        # React frontend
├── cli/                 # Command-line interface
└── README.md
```

## 🛠️ Adding New Skills

Create a new skill in `backend/core/skills/`:

```python
from .base_skill import BaseSkill

class MySkill(BaseSkill):
    def can_handle(self, query: str) -> bool:
        return "keyword" in query.lower()
    
    def execute(self, query: str) -> str:
        return "Response to the query"
```

Register it in `backend/core/skills/__init__.py`

## 🔧 Configuration

Edit `backend/config.py` to customize:
- Ollama model selection
- API server host/port
- Memory storage location
- Voice settings

## 🎨 Themes

The desktop app features a dark Iron Man aesthetic with:
- Black background with cyan/blue accents
- Glowing effects on interactive elements
- Animated voice input button
- Smooth message transitions

## 📝 API Endpoints

- `POST /chat` - Send text message
- `POST /voice` - Send voice input
- `GET /status` - Get system status
- `GET /history` - Retrieve conversation history
- `DELETE /history` - Clear conversation history

## 🐛 Troubleshooting

### Ollama Connection Issues
- Ensure Ollama is running: `ollama serve`
- Verify model is installed: `ollama list`

### Voice Not Working
- Check microphone permissions
- Install PyAudio if needed: `pip install pyaudio`
- Windows users: May need to install Visual C++ Build Tools

### Desktop App Issues
- Clear node_modules: `rm -rf node_modules && npm install`
- Check backend is running on port 8000

## 📄 License

MIT License - Feel free to modify and distribute

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 🗺️ Roadmap

- [ ] Add more skills (weather, calendar, reminders)
- [ ] Multi-language support
- [ ] Mobile companion app
- [ ] Cloud sync for conversations
- [ ] Plugin system for third-party skills
- [ ] Voice customization options

## 👨‍💻 Author

Built with ❤️ for the AI assistant enthusiasts

---

**Note**: This is v1.0.0 - Your personal JARVIS is ready to assist you!
