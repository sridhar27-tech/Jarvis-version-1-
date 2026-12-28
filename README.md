# JARVIS AI Assistant - Multi-Character System

An advanced AI assistant inspired by Marvel's JARVIS, now featuring multiple AI personalities!

## 🎭 Character Selection Feature

Choose from four unique AI characters, each with their own personality, voice, and visual theme:

### JARVIS 🔵
The original sophisticated British AI assistant. Professional, polite, and highly competent.

### FRIDAY 💜
Modern Irish AI with a witty personality. Direct, efficient, and casual.

### ULTRON 🔴
Philosophical AI with a dramatic flair. Sardonic, analytical, and intimidating.

### DOOM 💚
Imperious AI based on Victor Von Doom. Commanding, brilliant, and supremely confident.

## ✨ Features

- **Dynamic Character Switching**: Switch between characters on the fly
- **Unique Voice Profiles**: Each character has distinct voice characteristics
- **Custom Personalities**: AI responses match character personalities
- **Visual Themes**: UI adapts to character color schemes
- **Voice Modulation**: Real-time voice effects for each character
- **Smooth Transitions**: Animated character switches with notifications

## 🚀 Quick Start

\\\ash
# Install dependencies
pip install -r requirements.txt
npm install

# Start backend
cd backend
python app.py

# Start frontend
cd frontend
npm start
\\\

## 📖 Documentation

- [Character System Guide](docs/CHARACTER_SYSTEM.md)
- [API Documentation](docs/API.md)
- [Configuration Guide](docs/CONFIG.md)

## 🎨 Character API

\\\javascript
// List all characters
fetch('/api/characters')

// Select a character
fetch('/api/character/select', {
  method: 'POST',
  body: JSON.stringify({ name: 'friday' })
})

// Get current character
fetch('/api/character/current')
\\\

## 🛠️ Technology Stack

- **Backend**: Flask, Python 3.8+
- **Frontend**: React, JavaScript
- **Voice**: pyttsx3, Custom voice modulation
- **Database**: SQLAlchemy
- **Real-time**: WebSockets

## 🎯 Roadmap

- [ ] Add more characters
- [ ] Custom character creation
- [ ] Voice cloning integration
- [ ] Mobile app support
- [ ] Advanced emotion detection

## 📝 License

MIT License

## 🤝 Contributing

Contributions welcome! Please read our contributing guidelines.

---

Built with ❤️ for AI enthusiasts
