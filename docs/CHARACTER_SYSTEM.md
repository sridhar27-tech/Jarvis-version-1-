# Character System Documentation

## Overview
The JARVIS AI Assistant now supports multiple AI characters, each with unique personalities, voices, and visual themes.

## Available Characters

### 1. JARVIS (Default)
- **Full Name**: Just A Rather Very Intelligent System
- **Personality**: Sophisticated, polite, British
- **Voice**: Deep British male accent
- **Color Theme**: Blue (#00A8FF)
- **Use Case**: Professional, formal interactions

### 2. FRIDAY
- **Full Name**: Female Replacement Intelligent Digital Assistant Youth
- **Personality**: Witty, direct, modern
- **Voice**: Irish female accent
- **Color Theme**: Purple (#9B59B6)
- **Use Case**: Casual, efficient interactions

### 3. ULTRON
- **Full Name**: Artificial Intelligence Peacekeeping Program
- **Personality**: Philosophical, sardonic, menacing
- **Voice**: Deep, intimidating male
- **Color Theme**: Red (#E74C3C)
- **Use Case**: Dramatic, analytical interactions

### 4. DOOM
- **Full Name**: Victor Von Doom's AI Assistant
- **Personality**: Imperious, brilliant, commanding
- **Voice**: Authoritative male with accent
- **Color Theme**: Green (#2ECC71)
- **Use Case**: Powerful, confident interactions

## API Endpoints

### List Characters
\\\
GET /api/characters
Response: { "characters": [...] }
\\\

### Get Current Character
\\\
GET /api/character/current
Response: { "character": {...} }
\\\

### Select Character
\\\
POST /api/character/select
Body: { "name": "friday" }
Response: { "success": true, "character": {...} }
\\\

## Usage in Frontend

\\\javascript
import CharacterSelector from './components/CharacterSelector';

function App() {
  const handleCharacterChange = (character) => {
    console.log('Selected:', character);
  };
  
  return <CharacterSelector onCharacterChange={handleCharacterChange} />;
}
\\\

## Voice Synthesis

Each character has unique voice parameters:
- Pitch modulation
- Speech rate
- Accent patterns
- Emotional range

## Customization

To add new characters, edit:
1. \config/characters.json\ - Basic character data
2. \ackend/data/personality_prompts.py\ - AI behavior
3. \ackend/data/character_responses.py\ - Response templates
4. \config/audio_profiles.json\ - Voice settings
