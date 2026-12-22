# Custom Wake Word Training Guide

This guide will help you train and use custom wake words for JARVIS v2.0 instead of the default "Hey JARVIS".

## Overview

JARVIS supports custom wake words through three backends:
- **Porcupine** (Recommended) - High accuracy, commercial use with API key
- **Vosk** - Open-source, offline, free
- **Snowboy** (Legacy) - Older but still functional

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Method 1: Porcupine Custom Wake Words](#method-1-porcupine-custom-wake-words)
3. [Method 2: Vosk Custom Wake Words](#method-2-vosk-custom-wake-words)
4. [Method 3: Snowboy Custom Training](#method-3-snowboy-custom-training)
5. [Configuration](#configuration)
6. [Testing](#testing)
7. [Troubleshooting](#troubleshooting)

## Prerequisites

### Software Requirements
```bash
# Python 3.10+
python --version

# Install required dependencies
cd backend
pip install pvporcupine vosk pyaudio numpy scipy
```

### Hardware Requirements
- **Microphone**: Clear audio input (USB mic recommended)
- **Quiet Environment**: Minimal background noise for recording
- **Storage**: ~50MB per custom wake word model

## Method 1: Porcupine Custom Wake Words

Porcupine by Picovoice offers the highest accuracy and easiest setup for custom wake words.

### Step 1: Create Picovoice Account

1. Go to [https://console.picovoice.ai/](https://console.picovoice.ai/)
2. Sign up for a free account
3. Get your Access Key from the dashboard

### Step 2: Train Custom Wake Word

1. Go to **Porcupine** → **Wake Word Engine**
2. Click **"Train Custom Wake Word"**
3. Enter your wake word phrase (e.g., "Computer", "Alfred", "Friday")
4. Select your platform (Windows, Linux, macOS)
5. Click **"Train"** and wait for processing (~2-5 minutes)
6. Download the `.ppn` model file

### Step 3: Configure JARVIS

```bash
# 1. Add your Porcupine access key to .env
echo "PORCUPINE_ACCESS_KEY=your_access_key_here" >> .env

# 2. Place the .ppn file in the models directory
mkdir -p backend/models/wake_words
cp /path/to/your_wake_word.ppn backend/models/wake_words/

# 3. Update config in backend/config.py or via API
```

**Using the API:**
```python
import requests

response = requests.post("http://localhost:8000/api/voice/wake-word/configure", json={
    "backend": "porcupine",
    "wake_word": "custom",
    "model_path": "backend/models/wake_words/your_wake_word.ppn",
    "sensitivity": 0.5
})
```

### Step 4: Test Your Wake Word

```bash
cd backend
python -m core.wake_word_detector
# Speak your custom wake word
```

## Method 2: Vosk Custom Wake Words

Vosk is open-source and doesn't require API keys, but requires more manual setup.

### Step 1: Download Vosk Model

```bash
cd backend/models
# Download a small English model
wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
unzip vosk-model-small-en-us-0.15.zip
mv vosk-model-small-en-us-0.15 vosk-en-us
```

### Step 2: Create Grammar for Wake Word

Create a grammar file that only recognizes your wake word:

```bash
# Create grammar file
cat > backend/models/wake_words/my_wake_word.txt << EOF
computer
alfred
friday
jarvis
EOF
```

### Step 3: Configure Vosk Grammar Mode

```python
# In backend/config.py or via API
VOSK_CONFIG = {
    "model_path": "backend/models/vosk-en-us",
    "grammar_file": "backend/models/wake_words/my_wake_word.txt",
    "sample_rate": 16000
}
```

### Step 4: Alternative - Keyword Spotting

For better accuracy, use Vosk's keyword spotting:

```python
from core.wake_word_detector import WakeWordDetector

detector = WakeWordDetector(backend="vosk")
detector.set_keywords(["computer", "alfred", "friday"], threshold=0.8)
detector.start_detection()
```

## Method 3: Snowboy Custom Training

Snowboy allows community-trained models and custom training.

### Step 1: Record Training Samples

You need to record your wake word 3 times:

```bash
cd backend
python scripts/record_wake_word.py --output samples/sample1.wav --duration 2
python scripts/record_wake_word.py --output samples/sample2.wav --duration 2
python scripts/record_wake_word.py --output samples/sample3.wav --duration 2
```

### Step 2: Train Using Snowboy Website

1. Go to [https://snowboy.kitt.ai/](https://snowboy.kitt.ai/) (archived)
2. Or use the local training script:

```python
# backend/scripts/train_snowboy.py
import snowboy.snowboydetect as snowboydetect

def train_snowboy_model(samples, output_model, sensitivity=0.5):
    """
    Train a Snowboy model from audio samples
    
    Args:
        samples: List of paths to .wav files (3 samples recommended)
        output_model: Path to save .pmdl file
        sensitivity: Detection sensitivity (0.0-1.0)
    """
    # This requires the Snowboy training service
    # See: https://github.com/Kitt-AI/snowboy
    pass
```

### Step 3: Use Trained Model

```bash
# Place your .pmdl file
cp my_wake_word.pmdl backend/models/wake_words/

# Configure JARVIS
python -c "
from core.wake_word_detector import WakeWordDetector
detector = WakeWordDetector(backend='snowboy')
detector.load_model('backend/models/wake_words/my_wake_word.pmdl')
detector.start_detection()
"
```

## Configuration

### Configuration File

Edit `backend/config.py`:

```python
# Wake Word Configuration
WAKE_WORD_CONFIG = {
    # Backend: "porcupine", "vosk", "snowboy", or "auto"
    "backend": "porcupine",
    
    # Wake word phrase (for display/logging)
    "wake_word": "Hey Computer",
    
    # Model path (for custom models)
    "model_path": "backend/models/wake_words/computer.ppn",
    
    # Sensitivity (0.0-1.0, higher = more sensitive)
    "sensitivity": 0.5,
    
    # Audio settings
    "sample_rate": 16000,
    "frame_length": 512,
    
    # Detection settings
    "timeout_seconds": 30,  # Stop listening after this long
    "cooldown_seconds": 1.5  # Wait between detections
}
```

### Environment Variables

Create or update `.env`:

```bash
# Porcupine
PORCUPINE_ACCESS_KEY=your_picovoice_access_key

# Vosk
VOSK_MODEL_PATH=backend/models/vosk-en-us

# Snowboy
SNOWBOY_MODEL_PATH=backend/models/wake_words/my_wake_word.pmdl
SNOWBOY_SENSITIVITY=0.5
```

### Runtime Configuration via API

```bash
# Update wake word settings
curl -X POST http://localhost:8000/api/voice/wake-word/configure \
  -H "Content-Type: application/json" \
  -d '{
    "backend": "porcupine",
    "wake_word": "Hey Computer",
    "model_path": "backend/models/wake_words/computer.ppn",
    "sensitivity": 0.6
  }'

# Get current settings
curl http://localhost:8000/api/voice/wake-word/status
```

## Testing

### Test Script

Create `backend/scripts/test_wake_word.py`:

```python
#!/usr/bin/env python3
"""Test custom wake word detection"""

import sys
import time
from core.wake_word_detector import WakeWordDetector

def test_wake_word(backend="porcupine", model_path=None):
    """
    Test wake word detection
    
    Args:
        backend: Wake word backend to test
        model_path: Optional path to custom model
    """
    print(f"🎤 Testing {backend} wake word detection...")
    print("Speak your wake word to test (Ctrl+C to stop)\n")
    
    # Initialize detector
    detector = WakeWordDetector(backend=backend)
    
    if model_path:
        detector.load_model(model_path)
    
    # Set up detection callback
    detection_count = 0
    
    def on_wake_word_detected():
        nonlocal detection_count
        detection_count += 1
        print(f"\n✅ Wake word detected! (Count: {detection_count})")
        print("Speak again to test...\n")
    
    detector.on_wake_word = on_wake_word_detected
    
    # Start detection
    detector.start_detection()
    
    try:
        while True:
            time.sleep(0.1)
    except KeyboardInterrupt:
        print(f"\n\n📊 Test Results:")
        print(f"   Total detections: {detection_count}")
        print(f"   Backend: {backend}")
        detector.stop_detection()

if __name__ == "__main__":
    backend = sys.argv[1] if len(sys.argv) > 1 else "porcupine"
    model_path = sys.argv[2] if len(sys.argv) > 2 else None
    test_wake_word(backend, model_path)
```

Run the test:

```bash
# Test Porcupine with custom model
python backend/scripts/test_wake_word.py porcupine backend/models/wake_words/computer.ppn

# Test Vosk
python backend/scripts/test_wake_word.py vosk

# Test Snowboy
python backend/scripts/test_wake_word.py snowboy backend/models/wake_words/my_wake_word.pmdl
```

### Performance Benchmarking

```python
#!/usr/bin/env python3
"""Benchmark wake word detection accuracy"""

import time
import statistics
from core.wake_word_detector import WakeWordDetector

def benchmark_wake_word(backend, trials=10):
    """
    Benchmark wake word detection
    
    Args:
        backend: Backend to test
        trials: Number of test trials
    """
    print(f"🔬 Benchmarking {backend} wake word detection...")
    
    detector = WakeWordDetector(backend=backend)
    latencies = []
    
    def on_detection():
        end_time = time.time()
        latency = end_time - start_time
        latencies.append(latency)
        print(f"   Detection latency: {latency*1000:.1f}ms")
    
    detector.on_wake_word = on_detection
    detector.start_detection()
    
    print(f"\nSpeak your wake word {trials} times...")
    
    for i in range(trials):
        input(f"Press Enter before trial {i+1}, then speak... ")
        start_time = time.time()
        time.sleep(5)  # Wait for detection
    
    detector.stop_detection()
    
    if latencies:
        print(f"\n📊 Benchmark Results:")
        print(f"   Trials: {len(latencies)}/{trials}")
        print(f"   Average latency: {statistics.mean(latencies)*1000:.1f}ms")
        print(f"   Min latency: {min(latencies)*1000:.1f}ms")
        print(f"   Max latency: {max(latencies)*1000:.1f}ms")
        print(f"   Success rate: {len(latencies)/trials*100:.1f}%")

if __name__ == "__main__":
    import sys
    backend = sys.argv[1] if len(sys.argv) > 1 else "porcupine"
    benchmark_wake_word(backend)
```

## Troubleshooting

### Common Issues

#### 1. Wake Word Not Detected

**Problem**: Wake word is not being recognized

**Solutions**:
- **Adjust sensitivity**: Lower sensitivity (0.3-0.4) for fewer false positives, higher (0.6-0.7) for better detection
- **Check microphone**: Test with `python -m pyaudio` to verify audio input
- **Reduce background noise**: Use in a quiet environment
- **Speak clearly**: Enunciate the wake word clearly and consistently
- **Check model path**: Verify the model file exists and is readable

```python
# Adjust sensitivity via API
requests.post("http://localhost:8000/api/voice/wake-word/configure", json={
    "sensitivity": 0.7  # Increase for better detection
})
```

#### 2. Too Many False Positives

**Problem**: Wake word triggers when it shouldn't

**Solutions**:
- **Lower sensitivity**: Set to 0.3-0.4
- **Train with more samples**: Record in various conditions
- **Use longer wake word**: 2-3 syllables are better than 1
- **Enable cooldown**: Increase cooldown period

```python
WAKE_WORD_CONFIG = {
    "sensitivity": 0.35,  # Lower sensitivity
    "cooldown_seconds": 2.0  # Longer cooldown
}
```

#### 3. High Latency

**Problem**: Slow wake word detection response

**Solutions**:
- **Use Porcupine**: Fastest backend (~150ms)
- **Reduce frame length**: Smaller audio frames
- **Optimize audio processing**: Disable unnecessary features

```python
WAKE_WORD_CONFIG = {
    "backend": "porcupine",
    "frame_length": 512,  # Smaller frames
}

# Disable heavy audio processing
AUDIO_CONFIG = {
    "noise_reduce_enabled": False,
    "echo_cancel_enabled": False
}
```

#### 4. Porcupine API Key Error

**Problem**: "Invalid API key" or "Access denied"

**Solutions**:
- Verify API key in `.env` file
- Check API key hasn't expired (free tier)
- Ensure no extra spaces or quotes

```bash
# Check .env file
cat .env | grep PORCUPINE

# Should be:
PORCUPINE_ACCESS_KEY=your_key_here
# NOT:
PORCUPINE_ACCESS_KEY="your_key_here"  # No quotes!
```

#### 5. Vosk Model Not Found

**Problem**: "Model not found" or "Cannot load model"

**Solutions**:
```bash
# Download Vosk model
cd backend/models
wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
unzip vosk-model-small-en-us-0.15.zip

# Verify model directory structure
ls vosk-model-small-en-us-0.15/
# Should contain: am/, conf/, graph/, ...

# Update config
export VOSK_MODEL_PATH="$(pwd)/vosk-model-small-en-us-0.15"
```

### Debug Mode

Enable detailed logging:

```python
# In backend/config.py
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Enable wake word debug
WAKE_WORD_DEBUG = True
```

Or via environment:
```bash
export JARVIS_DEBUG=1
export WAKE_WORD_DEBUG=1
python backend/main.py
```

### Audio Device Issues

List available audio devices:
```python
import pyaudio

p = pyaudio.PyAudio()
for i in range(p.get_device_count()):
    info = p.get_device_info_by_index(i)
    print(f"{i}: {info['name']} (inputs: {info['maxInputChannels']})")
```

Select specific device:
```python
WAKE_WORD_CONFIG = {
    "audio_device_index": 1,  # Use device #1
    "sample_rate": 16000
}
```

## Best Practices

### Wake Word Selection

**Good wake words**:
- "Hey Computer" (3 syllables)
- "Hey Alfred" (3 syllables)
- "Okay Friday" (4 syllables)
- "Computer" (3 syllables)

**Avoid**:
- Single syllable: "Start", "Go", "Hey"
- Common words: "The", "And", "Yes"
- Similar to background noise: "Ssh", "Buzz"

### Training Tips

1. **Record in different conditions**:
   - Different rooms
   - Various distances from mic
   - Different speaking volumes
   - Different times of day

2. **Multiple speakers**: If multiple people will use JARVIS, have each record samples

3. **Consistent pronunciation**: Say the wake word the same way each time

4. **Background noise**: Train with realistic background noise levels

### Performance Optimization

```python
# Optimal configuration for accuracy + speed
WAKE_WORD_CONFIG = {
    "backend": "porcupine",  # Fastest + most accurate
    "sensitivity": 0.5,       # Balanced
    "frame_length": 512,      # Good latency
    "cooldown_seconds": 1.5   # Prevent false repeats
}

# Audio preprocessing
AUDIO_CONFIG = {
    "noise_reduce_enabled": True,
    "normalize_enabled": True,
    "vad_enabled": False,  # Not needed for wake word
    "highpass_freq": 80,
    "lowpass_freq": 8000
}
```

## Advanced Usage

### Multiple Wake Words

Support multiple wake words:

```python
from core.wake_word_detector import WakeWordDetector

detector = WakeWordDetector(backend="porcupine")

# Load multiple models
detector.load_model("backend/models/wake_words/computer.ppn", name="computer")
detector.load_model("backend/models/wake_words/jarvis.ppn", name="jarvis")

def on_wake_word(keyword):
    print(f"Wake word detected: {keyword}")
    # Different actions for different wake words
    if keyword == "computer":
        # Normal mode
        pass
    elif keyword == "jarvis":
        # Technical mode
        pass

detector.on_wake_word = on_wake_word
detector.start_detection()
```

### Context-Aware Wake Words

Change wake word based on context:

```python
class ContextAwareWakeWord:
    def __init__(self):
        self.detector = WakeWordDetector()
        self.current_context = "normal"
    
    def set_context(self, context):
        """Change wake word based on context"""
        self.current_context = context
        
        if context == "focused":
            # Require explicit wake word
            self.detector.set_sensitivity(0.3)
        elif context == "ambient":
            # More responsive
            self.detector.set_sensitivity(0.7)
    
    def on_wake_word(self):
        print(f"Wake word in {self.current_context} context")
```

### Wake Word + Voice Identification

Combine wake word with speaker identification:

```python
from core.wake_word_detector import WakeWordDetector
from core.voice_cloning_manager import VoiceProfileManager

detector = WakeWordDetector()
voice_manager = VoiceProfileManager()

def on_wake_word_with_speaker():
    # Record voice sample
    audio = detector.get_audio_buffer()
    
    # Identify speaker
    speaker = voice_manager.identify_speaker(audio)
    
    print(f"Wake word from: {speaker}")
    # Load user-specific preferences
    load_user_context(speaker)

detector.on_wake_word = on_wake_word_with_speaker
```

## Resources

### Official Documentation
- **Porcupine**: https://picovoice.ai/docs/porcupine/
- **Vosk**: https://alphacephei.com/vosk/
- **Snowboy**: https://github.com/Kitt-AI/snowboy

### Model Downloads
- **Vosk Models**: https://alphacephei.com/vosk/models
- **Porcupine Models**: https://console.picovoice.ai/

### Community
- **JARVIS Discord**: [Join our community]
- **GitHub Issues**: https://github.com/sridhar27-tech/Jarvis-version-1-/issues
- **Stack Overflow**: Tag `jarvis-ai`

## Example Projects

### 1. Home Automation Wake Word
```python
# "Hey Home" triggers home automation
detector = WakeWordDetector(backend="porcupine")
detector.load_model("models/hey_home.ppn")

def on_home_wake():
    print("Home automation activated")
    # Control lights, temperature, etc.

detector.on_wake_word = on_home_wake
```

### 2. Multi-Language Wake Words
```python
# Different wake words for different languages
detector = WakeWordDetector()
detector.load_model("models/hey_jarvis_en.ppn", name="en")
detector.load_model("models/hola_jarvis_es.ppn", name="es")

def on_wake_word(language):
    set_language(language)
    print(f"Wake word in {language}")
```

### 3. Wake Word Chaining
```python
# "Hey JARVIS" -> "Emergency" -> Trigger action
detector = WakeWordDetector()
state = "idle"

def on_wake_word():
    global state
    if state == "idle":
        state = "listening"
        print("Listening for command...")
        # Wait for "emergency"
    elif state == "listening":
        # Process emergency command
        handle_emergency()
        state = "idle"
```

---

## Need Help?

If you encounter issues not covered in this guide:

1. Check the [FAQ](FAQ.md)
2. Search [GitHub Issues](https://github.com/sridhar27-tech/Jarvis-version-1-/issues)
3. Ask on [Discord](https://discord.gg/jarvis)
4. Email: support@jarvis-ai.com

Happy training! 🎤✨
