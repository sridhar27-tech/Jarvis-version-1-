# JARVIS v2.1.0 Architecture

```mermaid
flowchart LR
    Desktop["Electron + React Desktop"] -->|"REST / WS / SSE"| Nginx["Nginx Reverse Proxy"]
    Mobile["React Native Mobile"] -->|"REST / WS"| Nginx
    CLI["JARVIS CLI"] -->|"REST / SSE"| Nginx
    Nginx --> API["FastAPI Backend"]
    API --> Brain["Multi-Model AI Brain + RAG"]
    API --> Skills["Skills & Plugin Manager"]
    API --> Cache["Redis / In-Memory TTL Cache"]
    API --> DB["SQLAlchemy + SQLite/Postgres"]
    API --> Voice["Vosk / Porcupine / Coqui TTS"]
```
