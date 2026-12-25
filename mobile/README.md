# JARVIS Mobile App (React Native / Expo)

Mobile client for JARVIS AI Assistant v2.0 supporting Android and iOS.

## Features
- JWT Authentication (Login & Registration)
- Real-time Chat with optional RAG Knowledge Base toggle
- Push-to-Talk Voice recording (`expo-av`)
- Expo Push & Local Notifications
- Configurable Backend URL in Settings

## Quick Start
```bash
cd mobile
npm install
npx expo start
```

## Building with EAS
```bash
npx eas build --platform android --profile preview
npx eas build --platform ios --profile production
```

## v2.1.0 Additions
- **Offline Message Queue** (`offlineQueue.js`): Automatically queues messages when offline and flushes when WebSocket reconnects.
- **Prompt Templates Screen**: Browse and insert reusable prompt templates directly into Chat.
- **Conversation History Screen**: Search and clear conversation history.
- **ThemeContext**: Dark and Cyberpunk Neon palette support.
