# JARVIS v2.0 Utility Scripts

Collection of helper scripts for training, testing, and configuration.

## Available Scripts

### Wake Word Training

#### `record_wake_word.py`
Record audio samples for custom wake word training.

```bash
# Record 3 samples with default settings
python scripts/record_wake_word.py --output samples/my_wake_word --samples 3

# List available audio devices
python scripts/record_wake_word.py --list-devices

# Record with specific device
python scripts/record_wake_word.py --output samples/jarvis --device 1 --samples 5

# Record longer samples
python scripts/record_wake_word.py --duration 3.0 --samples 3
```

**Options:**
- `--output, -o`: Output filename prefix (default: samples/wake_word)
- `--samples, -n`: Number of samples to record (default: 3)
- `--duration, -d`: Recording duration in seconds (default: 2.0)
- `--sample-rate, -sr`: Audio sample rate (default: 16000)
- `--device, -D`: Audio device index (default: system default)
- `--list-devices, -l`: List available audio devices
- `--no-processing`: Disable audio processing

#### `test_wake_word.py`
Test wake word detection with real-time feedback and statistics.

```bash
# Interactive testing (default)
python scripts/test_wake_word.py porcupine

# Test with custom model
python scripts/test_wake_word.py porcupine --model models/wake_words/my_wake_word.ppn

# Timed test (60 seconds)
python scripts/test_wake_word.py vosk --mode timed --duration 60

# Accuracy test (10 trials)
python scripts/test_wake_word.py porcupine --mode accuracy --trials 10

# Adjust sensitivity
python scripts/test_wake_word.py porcupine --sensitivity 0.7
```

**Options:**
- `backend`: Wake word backend (porcupine, vosk, snowboy, auto)
- `--model, -m`: Path to custom wake word model
- `--sensitivity, -s`: Detection sensitivity 0.0-1.0 (default: 0.5)
- `--mode`: Test mode (interactive, timed, accuracy)
- `--duration, -d`: Duration for timed test in seconds
- `--trials, -t`: Number of trials for accuracy test

## Prerequisites

Install required dependencies:

```bash
pip install -r requirements.txt
```

**Note:** Some scripts require additional system dependencies:
- **PyAudio**: May require system audio libraries
  - **Windows**: Usually works out of the box
  - **Linux**: `sudo apt-get install portaudio19-dev python3-pyaudio`
  - **macOS**: `brew install portaudio`

## See Also

- [Wake Word Training Guide](../../docs/WAKE_WORD_TRAINING.md) - Comprehensive training guide
- [API Documentation](../../docs/API.md) - REST API reference
- [Configuration Guide](../../docs/CONFIGURATION.md) - System configuration

## Troubleshooting

### "No module named 'pyaudio'"
Install PyAudio:
```bash
pip install pyaudio
```

### "ALSA errors" on Linux
Install ALSA development files:
```bash
sudo apt-get install libasound2-dev
```

### No audio input detected
1. Check microphone permissions
2. Test microphone: `python -m speech_recognition`
3. List devices: `python scripts/record_wake_word.py --list-devices`

## Contributing

To add new utility scripts:
1. Create script in this directory
2. Add documentation to this README
3. Import any dependencies gracefully with try/except
4. Include help text with argparse
