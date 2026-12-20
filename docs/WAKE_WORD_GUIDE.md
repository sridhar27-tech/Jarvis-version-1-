# Wake Word Detection Guide

JARVIS v2.0 supports hands-free activation using wake word detection. Say "Hey JARVIS" or your custom wake word to activate voice input.

## Supported Backends

### 1. Vosk (Recommended for Getting Started)
- **Pros**: Free, open-source, works offline
- **Cons**: Requires downloading language model (~50MB)
- **Setup**:
  ```bash
  pip install vosk
  
  # Download model
  wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
  unzip vosk-model-small-en-us-0.15.zip -d backend/models/
  ```

### 2. Porcupine (Best Accuracy)
- **Pros**: High accuracy, low CPU usage, custom wake words
- **Cons**: Requires free API key
- **Setup**:
  ```bash
  pip install pvporcupine
  
  # Get free access key from https://console.picovoice.ai/
  # Add to .env:
  PORCUPINE_ACCESS_KEY=your_key_here
  ```

### 3. Snowboy (Legacy)
- **Pros**: Offline, custom training
- **Cons**: Deprecated, no longer maintained
- **Status**: Supported for backward compatibility only

## Configuration

### API Endpoints

#### Get Status
```bash
GET /voice/wake-word/status
```

#### Configure Wake Word
```bash
POST /voice/wake-word/configure
{
  "wake_word": "jarvis",
  "backend": "vosk",
  "sensitivity": 0.5,
  "enabled": true
}
```

#### Start Listening
```bash
POST /voice/wake-word/start
```

#### Stop Listening
```bash
POST /voice/wake-word/stop
```

### Available Wake Words

| Wake Word | Description |
|-----------|-------------|
| jarvis | Classic AI assistant |
| computer | Star Trek style |
| hey jarvis | Natural greeting |
| ok jarvis | Command style |
| assistant | Generic |

For Porcupine, you can also use:
- alexa
- hey google
- ok google
- hey siri

### Custom Wake Words

#### With Porcupine
1. Visit [Picovoice Console](https://console.picovoice.ai/)
2. Train custom wake word
3. Download .ppn file
4. Place in `backend/models/`
5. Use in configuration

#### With Vosk
Vosk uses continuous speech recognition, so any phrase can be detected. Configure via API:
```python
{
  "wake_word": "your custom phrase",
  "backend": "vosk"
}
```

## Sensitivity Settings

- **0.0 - 0.3**: Very low (fewer false positives, may miss)
- **0.3 - 0.5**: Low to medium (balanced)
- **0.5 - 0.7**: Medium to high (recommended)
- **0.7 - 1.0**: Very high (more false positives)

## Usage Examples

### Python Client
```python
import requests

# Start wake word detection
response = requests.post(
    "http://localhost:8000/voice/wake-word/start",
    headers={"Authorization": f"Bearer {token}"}
)

print(response.json())
# Output: {"success": true, "message": "Started listening for wake word 'jarvis'"}
```

### Desktop App
The desktop app automatically manages wake word detection based on user settings.

### CLI
```bash
# Start listening
jarvis wake-word start

# Stop listening
jarvis wake-word stop

# Configure
jarvis wake-word config --word "hey jarvis" --backend vosk
```

## Troubleshooting

### No wake word detected
1. Check microphone permissions
2. Verify backend is initialized
3. Increase sensitivity
4. Test microphone with: `python -m speech_recognition`

### Too many false positives
1. Decrease sensitivity
2. Use Porcupine backend for better accuracy
3. Choose distinctive wake word

### High CPU usage
1. Use Porcupine (optimized for low CPU)
2. Reduce sample rate (may affect accuracy)
3. Use smaller Vosk model

### Model not found (Vosk)
```bash
# Download and extract model
cd backend/models
wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
unzip vosk-model-small-en-us-0.15.zip
```

## Best Practices

1. **Choose Right Backend**:
   - Development: Vosk (free, easy setup)
   - Production: Porcupine (better accuracy)

2. **Sensitivity Tuning**:
   - Start at 0.5
   - Adjust based on environment noise
   - Test in target environment

3. **Wake Word Selection**:
   - Choose distinctive word/phrase
   - Avoid common words
   - 2-3 syllables ideal

4. **Resource Management**:
   - Stop detection when not needed
   - Use background tasks for continuous listening
   - Monitor CPU/memory usage

## Integration with Voice Assistant

Wake word detection automatically triggers:
1. Voice input activation
2. Visual feedback (desktop app)
3. Audio prompt (optional beep)
4. STT engine start
5. Response generation

## Security Considerations

- Wake word detection runs locally
- No audio sent to cloud (Vosk)
- Porcupine: minimal data for key validation only
- User can disable at any time
- Audio buffer immediately discarded if no match

## Performance Metrics

| Backend | CPU Usage | Memory | Latency | Accuracy |
|---------|-----------|--------|---------|----------|
| Porcupine | ~2% | ~10MB | <100ms | 95%+ |
| Vosk | ~5-10% | ~50MB | ~200ms | 85-90% |
| Snowboy | ~3-5% | ~20MB | ~150ms | 80-85% |

*Note: Metrics vary by hardware and environment*
