# Vosk Speech Recognition Fallback

JARVIS v2.0 includes robust Vosk integration as a fallback speech recognition system. Vosk is an open-source, offline-capable speech recognition toolkit that provides reliable wake word detection and transcription without requiring API keys or internet connectivity.

## Features

### 🔊 Wake Word Detection
- Offline wake word detection
- Low latency streaming recognition
- Partial result support for instant feedback
- Multiple wake word support ("jarvis", "computer", "hey assistant", etc.)

### 🌍 Multi-language Support
- **English** (US): Small (40MB) and Medium (1.8GB) models
- **Spanish**: Small model (39MB)
- **French**: Small model (41MB)
- **German**: Small model (45MB)
- **Hindi**: Small model (42MB)

### 📦 Automatic Model Management
- Automatic model download on first use
- Model caching for offline operation
- Multiple model sizes (small for wake words, large for transcription)
- Disk space management with model deletion API

### 🔄 Fallback Architecture
When Porcupine (commercial solution) is unavailable or fails:
1. JARVIS automatically switches to Vosk
2. No configuration changes needed
3. Seamless transition with no interruption
4. Models download automatically in background

## Installation

### Python Package

```bash
pip install vosk
```

The Vosk package is included in `backend/requirements.txt`:

```
vosk==0.3.45
```

### Models

Models are automatically downloaded when needed. First run will download ~40MB for the English small model.

Manual download (optional):
```bash
# Download from https://alphacephei.com/vosk/models
# Extract to: backend/models/vosk-model-small-en-us-0.15
```

## Usage

### Basic Wake Word Detection

```python
from core.vosk_fallback import create_vosk_fallback

# Create recognizer (downloads model if needed)
recognizer = create_vosk_fallback(
    language="en",
    model_size="small",
    sample_rate=16000
)

# Check availability
if recognizer.is_available():
    # Detect wake word in audio stream
    is_detected = recognizer.detect_wake_word(audio_bytes, "jarvis")
    
    if is_detected:
        print("Wake word detected!")
```

### Full Transcription

```python
# Transcribe audio file
results = recognizer.transcribe_file("audio.wav")

for result in results:
    print(f"Text: {result['text']}")
    
# Or streaming transcription
text = recognizer.recognize_audio(audio_chunk)
if text:
    print(f"Recognized: {text}")
```

### Integration with Wake Word Detector

```python
from core.wake_word_detector import create_wake_word_detector

# Vosk is automatically used as fallback
detector = create_wake_word_detector(
    wake_word="jarvis",
    sensitivity=0.5,
    backend="vosk"  # or "porcupine" (falls back to vosk if unavailable)
)

# Start listening
detector.start_listening()
```

## API Endpoints

### Check Vosk Status

```bash
GET /api/vosk/status

Response:
{
  "available": true,
  "installed_models": ["en-small", "es-small"],
  "available_languages": ["en", "es", "fr", "de", "hi"],
  "default_language": "en"
}
```

### List Available Models

```bash
GET /api/vosk/models

Response:
[
  {
    "language": "en",
    "size": "small",
    "name": "vosk-model-small-en-us-0.15",
    "url": "https://...",
    "size_mb": 40,
    "installed": true
  },
  ...
]
```

### Download Model

```bash
POST /api/vosk/models/download
{
  "language": "es",
  "size": "small"
}

Response:
{
  "success": true,
  "message": "Model downloaded successfully",
  "language": "es",
  "size": "small",
  "path": "backend/models/vosk-model-small-es-0.42"
}
```

### Check Model Installation

```bash
POST /api/vosk/models/check
{
  "language": "en",
  "size": "small"
}

Response:
{
  "language": "en",
  "size": "small",
  "installed": true,
  "path": "backend/models/vosk-model-small-en-us-0.15",
  "size_mb": 40
}
```

### Transcribe Audio File

```bash
POST /api/vosk/transcribe
Content-Type: multipart/form-data

file: audio.wav (16kHz, mono, 16-bit PCM)
language: en
model_size: small

Response:
{
  "success": true,
  "text": "this is the transcribed text",
  "language": "en"
}
```

### Delete Model

```bash
DELETE /api/vosk/models/en/small

Response:
{
  "success": true,
  "message": "Model en-small deleted successfully",
  "freed_mb": 40
}
```

### Test Vosk

```bash
GET /api/vosk/test

Response:
{
  "success": true,
  "message": "Vosk fallback is operational",
  "available": true,
  "language": "en",
  "model_size": "small",
  "sample_rate": 16000
}
```

## Configuration

### Environment Variables

No API keys required! Vosk is completely offline and free.

Optional configuration in `.env`:

```env
# Voice backend preference (porcupine or vosk)
VOICE_BACKEND=vosk

# Default language for Vosk
VOSK_LANGUAGE=en

# Model size (small or medium)
VOSK_MODEL_SIZE=small
```

### Model Storage

Models are stored in: `backend/models/`

Directory structure:
```
backend/models/
├── vosk-model-small-en-us-0.15/
│   ├── am/
│   ├── graph/
│   ├── rescore/
│   └── ...
├── vosk-model-small-es-0.42/
└── ...
```

## Performance

### Model Sizes

| Language | Size  | Disk Space | Download Time (10 Mbps) | Accuracy |
|----------|-------|------------|-------------------------|----------|
| English  | Small | 40 MB      | ~30 seconds             | Good     |
| English  | Medium| 1.8 GB     | ~15 minutes             | Excellent|
| Spanish  | Small | 39 MB      | ~30 seconds             | Good     |
| French   | Small | 41 MB      | ~30 seconds             | Good     |
| German   | Small | 45 MB      | ~35 seconds             | Good     |
| Hindi    | Small | 42 MB      | ~32 seconds             | Good     |

### Latency

- **Wake word detection**: <100ms after word completion
- **Streaming transcription**: Real-time (1:1 ratio)
- **File transcription**: Faster than real-time (3:1 ratio)

### Resource Usage

- **CPU**: 5-15% (single core)
- **Memory**: 100-500 MB (depending on model size)
- **Disk I/O**: Minimal after model load

## Troubleshooting

### Model Download Fails

**Problem**: Network error during model download

**Solution**:
```bash
# Manual download
wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
unzip vosk-model-small-en-us-0.15.zip -d backend/models/
```

### Low Accuracy

**Problem**: Wake word not detected reliably

**Solutions**:
1. Use larger model (medium instead of small)
2. Improve microphone quality
3. Reduce background noise
4. Adjust sensitivity in wake word detector
5. Train custom pronunciation

### High CPU Usage

**Problem**: Vosk using too much CPU

**Solutions**:
1. Use smaller model
2. Reduce sample rate (if quality allows)
3. Process audio in larger chunks
4. Limit concurrent recognizers

### Model Not Found

**Problem**: "Vosk model not found" error

**Solutions**:
```bash
# Check model directory
ls backend/models/

# Download model via API
curl -X POST http://localhost:8000/api/vosk/models/download \
  -H "Content-Type: application/json" \
  -d '{"language": "en", "size": "small"}'

# Or manually place model in backend/models/
```

## Comparison: Porcupine vs Vosk

| Feature              | Porcupine | Vosk |
|---------------------|-----------|------|
| **License**         | Commercial| Apache 2.0 |
| **API Key**         | Required  | None |
| **Offline**         | Yes       | Yes |
| **Accuracy**        | Excellent | Good |
| **Languages**       | 13+       | 20+ |
| **Custom wake words**| Yes      | Limited |
| **Latency**         | <50ms     | <100ms |
| **Model size**      | 1-2 MB    | 40-1800 MB |
| **Cost**            | Free tier | Free |

## Advanced Usage

### Custom Language Model

```python
from core.vosk_fallback import VoskFallbackRecognizer

# Use custom model path
recognizer = VoskFallbackRecognizer(
    language="en",
    model_size="small",
    sample_rate=16000
)

# Manual model loading
recognizer.model = Model("/path/to/custom/model")
```

### Batch Processing

```python
import glob

# Process multiple files
audio_files = glob.glob("recordings/*.wav")

for audio_file in audio_files:
    results = recognizer.transcribe_file(audio_file)
    print(f"{audio_file}: {results}")
```

### Real-time Streaming with Callback

```python
def on_text_recognized(text):
    print(f"Recognized: {text}")

# Process audio stream
while True:
    audio_chunk = mic.read()
    text = recognizer.recognize_audio(audio_chunk)
    if text:
        on_text_recognized(text)
```

## Testing

Run the test suite:

```bash
cd backend
python tests/test_vosk_fallback.py
```

Or with pytest:

```bash
pytest tests/test_vosk_fallback.py -v
```

## Contributing

To add support for a new language:

1. Find model at https://alphacephei.com/vosk/models
2. Add to `MODELS` dict in `vosk_fallback.py`:
```python
"<lang_code>": {
    "small": {
        "name": "vosk-model-small-<lang>-<version>",
        "url": "https://...",
        "size_mb": <size>
    }
}
```
3. Test with new language
4. Update documentation

## References

- **Vosk Homepage**: https://alphacephei.com/vosk/
- **Vosk GitHub**: https://github.com/alphacep/vosk-api
- **Model Downloads**: https://alphacephei.com/vosk/models
- **API Documentation**: https://alphacephei.com/vosk/api

## License

Vosk is licensed under Apache 2.0. JARVIS integration code follows the project license.

---

**Next**: [Wake Word Detection](WAKE_WORD.md) | [Voice Features](VOICE_FEATURES.md)
