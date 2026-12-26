# Changelog

All notable changes to JARVIS AI Assistant will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.2.0] - 2026-12-26

### Added
- **Feature Flags & Webhooks**: Runtime `FeatureFlagManager` (`/api/flags`) and HMAC-SHA256 signed `WebhookDispatcher` (`/api/webhooks`)
- **Rate Limiting, Analytics & Tagging**: `TokenBucketRateLimiter`, `UsageAnalytics` (`/api/analytics`), and `ConversationTagger` (`/api/tags`)
- **New Skills**: `UnitConverterSkill`, `PasswordGeneratorSkill`, `PomodoroSkill`, and `TodoSkill`
- **Notifications, Shortcuts & Clipboard**: `NotificationHub` (`/api/notifications`), `KeyboardShortcuts`, and `ClipboardHistory` (`/api/clipboard`)
- **Desktop v2.2**: `FeatureFlagsModal`, `AnalyticsModal`, `TodoPanel`, `NotificationsDrawer`, and `ClipboardHistoryModal`
- **CLI & Docs**: `flags`, `analytics`, and `notifications` CLI commands plus `docs/API_V2_2.md`

## [2.1.0] - 2026-12-25

### Added
- **Plugin & Scheduler Core**: Dynamic `PluginManager`, `TaskScheduler`, and REST APIs (`/api/plugins`, `/api/scheduler`)
- **Observability & Audit**: `MetricsCollector`, `/api/metrics`, `/api/health/detailed`, `AuditLogger`, and `/api/audit/logs`
- **Skills & Prompt Library**: `CalculatorSkill`, `SystemInfoSkill`, `NoteSkill`, `ReminderSkill`, and `PromptLibrary` (`/api/prompts`)
- **Streaming & GitHub**: `/chat/stream` Server-Sent Events (SSE) endpoint and GitHub integration (`/api/github`)
- **Desktop v2.1**: Command Palette (`Ctrl+K`), Knowledge Base RAG panel, Plugins panel, Prompt Library modal, System Metrics modal, Markdown export & rendering
- **Mobile v2.1**: Offline message queue with auto-retry, PromptTemplatesScreen, ConversationHistoryScreen, and ThemeContext
- **CLI, Security, & Docs**: `stream-ask`, `plugins`, `metrics`, `prompts`, `export-chat`, `SECURITY.md`, Dependabot, and `docs/ARCHITECTURE.md`

## [2.0.0] - 2026-12-24

### Added
- **Database & Auth**: SQLAlchemy + Alembic migrations, JWT authentication, and per-user settings
- **Multi-Model AI & RAG**: Ollama, OpenAI, and Anthropic model switching plus ChromaDB RAG pipeline
- **Advanced Voice**: Wake word detection (Porcupine/Vosk/Snowboy), Coqui TTS, voice cloning, multi-language support, and audio denoising
- **Integrations**: Home Assistant, MQTT, Google Calendar, Gmail, Spotify, OpenWeatherMap, RSS feeds, and Selenium browser automation
- **Real-Time & Caching**: WebSocket `/ws/{client_id}` endpoint and Redis/in-memory TTL cache manager
- **Desktop UI/UX**: Cyberpunk & Minimal Light themes, VoiceVisualizer, AuthModal, SettingsPanel, System Tray, and native notifications
- **Mobile App**: React Native / Expo client (`mobile/`) with Auth, Chat (RAG toggle), Voice, Settings, and EAS build configs
- **DevOps & Testing**: `Dockerfile`, `docker-compose.yml`, `nginx.conf`, GitHub Actions CI/CD, unit test suite, and cloud deployment guides

## [1.0.0] - 2024-01-01

### Added
- **Core AI Brain**: Ollama integration with Llama 3 model support
- **Backend API**: FastAPI server with REST endpoints
- **Desktop Application**: Electron + React app with Iron Man themed UI
- **CLI Interface**: Command-line tool with multiple interaction modes
- **Voice Input**: Speech recognition with microphone support (Windows compatible)
- **Voice Output**: Text-to-speech using pyttsx3
- **Conversation Memory**: JSON file-based persistent storage
- **Skills System**: Extensible architecture for adding new capabilities
  - Greet Skill: Responds to greetings
  - Time Skill: Provides current time and date
  - Web Search Skill: DuckDuckGo integration
- **API Endpoints**:
  - POST /chat - Text-based conversation
  - POST /voice - Voice input processing
  - GET /status - System health check
  - GET /history - Conversation retrieval
  - DELETE /history - Clear conversation
- **UI Components**:
  - ChatWindow with scrollable message display
  - MessageBubble with user/JARVIS styling
  - VoiceButton with animated microphone
  - StatusBar showing connection status
- **Error Handling**: Comprehensive error management across all layers
- **Documentation**: Complete README with setup and usage instructions

### Technical Details
- Python 3.8+ backend with FastAPI framework
- Node.js 18+ desktop application
- Ollama as local LLM provider (no API keys required)
- CORS enabled for cross-origin requests
- Pydantic schemas for request/response validation
- React hooks for state management
- Vite for fast development and building
- Click for CLI command structure

### Dependencies
- Backend: fastapi, uvicorn, ollama, speech_recognition, pyttsx3, duckduckgo_search
- Desktop: electron, react, vite, axios
- CLI: click, requests

### Known Limitations
- Voice input requires microphone permissions
- Ollama must be running locally
- Windows-optimized (cross-platform support planned)

## [Unreleased]

### Planned Features
- Weather skill integration
- Calendar and reminder system
- Multi-language support
- Cloud synchronization
- Mobile companion app
- Custom voice profiles
- Plugin marketplace
- Advanced context understanding
- System automation capabilities
- Smart home integration

---

For more information, visit the project repository or read the README.md file.
