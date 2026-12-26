# JARVIS - AI Assistant v2.0.0

A powerful JARVIS-like AI assistant with voice interaction, multi-user support, RAG system, and extensive integrations. Built with Ollama, FastAPI, Electron, and React.
currently developing the next version of the prototype for jarvis but gonna name it as friday

## 🎯 Key Features v2.0

### Core Enhancements
- **Multi-user Support**: User authentication with JWT, individual profiles and settings
- **SQLite Database**: Persistent storage for conversations, messages, and user data
- **Plugin System**: Dynamic skill loading and hot reload capability
- **Context Engine**: Advanced conversation awareness with summarization and entity extraction

### AI Improvements
- **Multi-model Support**: Switch between Ollama models (Llama3, Mistral, CodeLlama)
- **RAG System**: Local document ingestion with vector embeddings (ChromaDB)
- **Personality Modes**: Professional, casual, technical, and creative response styles
- **Emotion Detection**: Sentiment analysis to adjust responses

### Advanced Voice
- **Wake Word Detection**: "Hey JARVIS" activation with Porcupine/Vosk
- **Voice Cloning**: Custom TTS voices with Coqui TTS or ElevenLabs
- **Multi-language**: Support for English, Spanish, French, German, Hindi
- **Audio Processing**: Noise reduction, echo cancellation, VAD

### Integrations
- **Smart Home**: Home Assistant integration, MQTT client
- **Calendar**: Google Calendar API for events and scheduling
- **Email**: Gmail integration for reading and sending emails
- **Music**: Spotify API for playback control
- **Browser Automation**: Selenium for web scraping and form filling
- **Weather**: OpenWeatherMap integration
- **News**: RSS feed aggregator with summarization

### Security & Performance
- **JWT Authentication**: Secure token-based authentication
- **Rate Limiting**: Per-user rate limits and DDoS protection
- **Caching**: Redis integration for response caching
- **Encryption**: Encrypted conversation storage

## 📋 Prerequisites

1. **Python 3.10+**: Download from [python.org](https://python.org)
2. **Node.js 18+**: Download from [nodejs.org](https://nodejs.org)
3. **Ollama**: Download and install from [ollama.com](https://ollama.com)
4. **Redis** (Optional): For caching - [redis.io](https://redis.io)

## 🚀 Quick Start

### Step 1: Install Ollama and Pull Model

```bash
# Install Ollama from https://ollama.com/download

# Pull the Llama 3 model
ollama pull llama3

# Alternative models:
ollama pull mistral
ollama pull codellama
```

### Step 2: Setup Backend

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Setup environment variables
cp ../.env.example .env
# Edit .env with your configuration

# Initialize database
python -c "from database import init_db; init_db()"

# Run migrations (optional)
alembic upgrade head

# Start backend server
python main.py
```

Backend will be available at `http://localhost:8000`

### Step 3: Setup Desktop App

```bash
cd desktop

# Install dependencies
npm install

# Start development server
npm run dev
```

Desktop app will open automatically.

### Step 4: CLI Usage

```bash
cd cli

# Install CLI tool
pip install -e .

# Run JARVIS
jarvis

# Or with specific options
jarvis --voice  # Enable voice input
jarvis chat     # Start chat session
jarvis config   # View configuration
```

## 📚 API Documentation

Once the backend is running, visit:
- **Interactive API Docs**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc

### Authentication

#### Register a new user
```bash
POST /auth/register
{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "securepassword123",
  "full_name": "John Doe"
}
```

#### Login
```bash
POST /auth/login
{
  "username": "john_doe",
  "password": "securepassword123"
}
```

Returns access_token and refresh_token for authenticated requests.

#### Using the API
```bash
# Include token in Authorization header
Authorization: Bearer <your_access_token>

# Or use API key
X-API-Key: <your_api_key>
```

### Core Endpoints

#### Conversations
- `POST /conversations` - Create new conversation
- `GET /conversations` - List user's conversations
- `GET /conversations/{id}` - Get specific conversation
- `PATCH /conversations/{id}` - Update conversation metadata
- `DELETE /conversations/{id}` - Delete conversation

#### Messages
- `POST /conversations/{id}/messages` - Add message to conversation
- `GET /conversations/{id}/messages` - Get conversation messages

#### User Settings
- `GET /users/me/settings` - Get user settings
- `PATCH /users/me/settings` - Update settings
- `GET /users/me/stats` - Get user statistics

#### AI Models (New in v2.0)
- `GET /models` - List all available AI models with filtering
- `GET /models/{model_id}` - Get detailed model information
- `POST /models/switch` - Switch the active AI model
- `POST /models/test` - Test a model with a sample prompt
- `GET /models/providers/list` - List providers and their models
- `GET /models/capabilities/list` - List capabilities by models

**Example: Switch Model**
```bash
POST /models/switch
{
  "model_id": "claude-3-sonnet-20240229"
}
```

**Example: List Available Models**
```bash
GET /models?available_only=true&capability=code

Response:
{
  "models": [
    {
      "id": "llama3",
      "name": "Llama 3",
      "provider": "ollama",
      "capabilities": ["chat", "code"],
      "context_window": 8192,
      "max_tokens": 4096,
      "cost_per_1k_tokens": 0.0,
      "requires_api_key": false,
      "is_available": true,
      "description": "Meta's Llama 3 - Powerful general-purpose model"
    }
  ],
  "total": 5,
  "default_model": "llama3"
}
```

#### Multi-Language Support (New in v2.0)

**Enhanced Language Detection**
- `POST /api/languages/detect` - Basic language detection
- `POST /api/languages/detect/enhanced` - Multi-backend ensemble detection  
- `POST /api/languages/detect/audio` - Detect language from audio transcriptions
- `GET /api/languages/detect/statistics` - Get detection statistics
- `POST /api/languages/detect/cache/clear` - Clear detection cache

**Language Management**
- `GET /api/languages/list` - List all supported languages (12+)
- `GET /api/languages/{code}` - Get language information
- `POST /api/languages/translate` - Translate text between languages
- `POST /api/languages/phrase` - Get common phrases in any language
- `GET /api/languages/phrases/{code}` - Get all phrases for a language
- `GET /api/languages/tts/model/{code}` - Get TTS model for language
- `POST /api/languages/normalize` - Normalize language codes
- `GET /api/languages/statistics` - Get language statistics

**Example: Enhanced Detection**
```bash
POST /api/languages/detect/enhanced
{
  "text": "Bonjour, comment allez-vous?",
  "use_ensemble": true,
  "min_length": 10
}

Response:
{
  "language_code": "fr",
  "language_name": "French",
  "confidence": 0.95,
  "method": "ensemble",
  "alternatives": [
    {"language": "en", "confidence": 0.03},
    {"language": "es", "confidence": 0.02}
  ],
  "detected_text": "Bonjour, comment allez-vous?"
}
```

**Example: Audio Language Detection**
```bash
POST /api/languages/detect/audio
{
  "transcriptions": [
    "Hello, how are you?",
    "I am doing well, thank you.",
    "What can I help you with today?"
  ],
  "weights": [1.0, 1.0, 1.0]
}

Response:
{
  "language_code": "en",
  "language_name": "English",
  "confidence": 0.98,
  "method": "audio_aggregate",
  "alternatives": []
}
```

**Supported Languages:**
- English (en), Spanish (es), French (fr), German (de)
- Hindi (hi), Italian (it), Portuguese (pt), Russian (ru)
- Japanese (ja), Chinese (zh), Korean (ko), Arabic (ar)

**Detection Backends:**
- `langdetect`: Fast, accurate multi-language detection
- `langid`: High-performance language identification
- `polyglot`: NLP-powered detection with confidence scoring
- `heuristic`: Fallback character-based detection

## 🔧 Configuration

### Environment Variables

Copy `.env.example` to `.env` and configure:

```env
# Database
DATABASE_URL=sqlite:///./data/jarvis.db

# Authentication
JWT_SECRET_KEY=your-secret-key-here

# AI Models
OLLAMA_MODEL=llama3
OPENAI_API_KEY=optional
ANTHROPIC_API_KEY=optional

# Integrations
SPOTIFY_CLIENT_ID=your_spotify_id
GOOGLE_CLIENT_ID=your_google_id
HOME_ASSISTANT_URL=http://homeassistant.local:8123
OPENWEATHERMAP_API_KEY=your_weather_key

# Voice
PORCUPINE_ACCESS_KEY=your_porcupine_key
ELEVENLABS_API_KEY=your_elevenlabs_key
```

### User Settings

Customize your experience through the settings API:

```json
{
  "preferred_model": "llama3",
  "personality_mode": "professional",
  "voice_enabled": true,
  "voice_language": "en",
  "theme": "dark",
  "wake_word": "hey jarvis"
}
```

## 🏗️ Project Structure

```
jarvis/
├── backend/              # FastAPI backend
│   ├── alembic/         # Database migrations
│   ├── api/             # API routes
│   ├── auth/            # Authentication
│   ├── core/            # AI brain, voice, skills
│   ├── database/        # SQLAlchemy models & CRUD
│   └── main.py          # Application entry point
├── desktop/             # Electron app
│   ├── src/
│   │   ├── components/  # React components
│   │   └── App.jsx      # Main app
│   └── main.js          # Electron main process
├── cli/                 # Command-line interface
│   └── jarvis_cli.py    # CLI implementation
├── data/                # Database and storage
└── .env.example         # Environment configuration template
```

## 🧪 Development

### Running Tests

```bash
cd backend
pytest

cd desktop
npm test
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one version
alembic downgrade -1

# Migrate from v1.0 JSON
python -m database.migrate_from_json
```

### Adding Skills

Create a new skill in `backend/core/skills/`:

```python
from .base_skill import BaseSkill

class MySkill(BaseSkill):
    def __init__(self):
        super().__init__(
            name="my_skill",
            description="My custom skill",
            triggers=["keyword1", "keyword2"]
        )
    
    def execute(self, query: str, context: dict) -> str:
        return "Skill response"
```

## 🐳 Docker Deployment

```bash
# Build and run with Docker Compose (backend + Redis + Nginx)
docker compose up -d --build

# Or build backend manually
docker build -t jarvis-backend ./backend
docker run -p 8000:8000 jarvis-backend
```

## ☁️ Cloud Deployment Guides

- [API v2.2 Reference](docs/API_V2_2.md)
- [API v2.1 Reference](docs/API_V2_1.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [AWS EC2 & ECS Guide](docs/DEPLOYMENT_AWS.md)
- [Azure Container Apps Guide](docs/DEPLOYMENT_AZURE.md)
- [Railway Deployment Guide](docs/DEPLOYMENT_RAILWAY.md)

## 📱 Mobile App

React Native / Expo app available in the `mobile/` directory (see [mobile/README.md](mobile/README.md)):

```bash
cd mobile
npm install
npx expo start
```

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## 📄 License

MIT License - see [LICENSE](LICENSE)

## 🆘 Troubleshooting

### Ollama Connection Issues
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama service
ollama serve
```

### Database Issues
```bash
# Reset database
rm data/jarvis.db
python -c "from database import init_db; init_db()"
```

### Authentication Issues
- Ensure JWT_SECRET_KEY is set in .env
- Check token expiration (default 30 minutes)
- Regenerate API key if needed

## 🔗 Resources

- [Documentation](https://github.com/sridhar27-tech/Jarvis-version-1-/wiki)
- [API Reference](http://localhost:8000/docs)
- [Ollama Models](https://ollama.com/library)
- [Discord Community](https://discord.gg/jarvis)

## 📊 Version History

### v2.0.0 (Current)
- Multi-user support with authentication
- SQLite database with Alembic migrations
- RAG system with ChromaDB
- Advanced voice features
- Extensive integrations (Spotify, Google, Home Assistant, etc.)
- Mobile app
- API documentation
- Docker support
- CI/CD pipelines

### v1.0.0
- Initial release
- Single-user local AI assistant
- Basic voice interaction
- Desktop and CLI interfaces
- JSON-based storage

---

Built with ❤️ by the JARVIS team
and currently version 2 is under development 
