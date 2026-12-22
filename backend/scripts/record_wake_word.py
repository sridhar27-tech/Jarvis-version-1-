#!/usr/bin/env python3
"""
Record Wake Word Samples for Training

Records audio samples for custom wake word training.
Supports Snowboy, Porcupine, and generic training.
"""

import sys
import os
import argparse
import numpy as np
import wave
import pyaudio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.audio_processor import AudioProcessor, AudioConfig


class WakeWordRecorder:
    """Record wake word samples for training"""
    
    def __init__(self, sample_rate=16000, channels=1, duration=2.0):
        """
        Initialize recorder.
        
        Args:
            sample_rate: Audio sample rate
            channels: Number of audio channels
            duration: Recording duration in seconds
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.duration = duration
        self.chunk = 1024
        
        # Initialize audio processor for enhancement
        audio_config = AudioConfig(
            sample_rate=sample_rate,
            channels=channels,
            noise_reduce_enabled=True,
            normalize_enabled=True,
            vad_enabled=False
        )
        self.audio_processor = AudioProcessor(audio_config)
        
        # Initialize PyAudio
        self.audio = pyaudio.PyAudio()
    
    def list_devices(self):
        """List available audio input devices"""
        print("\n🎤 Available Audio Devices:\n")
        
        for i in range(self.audio.get_device_count()):
            info = self.audio.get_device_info_by_index(i)
            if info['maxInputChannels'] > 0:
                print(f"  [{i}] {info['name']}")
                print(f"      Sample Rate: {int(info['defaultSampleRate'])} Hz")
                print(f"      Channels: {info['maxInputChannels']}")
                print()
    
    def record_sample(self, device_index=None, process_audio=True):
        """
        Record a single wake word sample.
        
        Args:
            device_index: Audio device index (None for default)
            process_audio: Apply audio processing
            
        Returns:
            Numpy array of audio data
        """
        print(f"🔴 Recording for {self.duration} seconds...")
        print("   Speak your wake word NOW!\n")
        
        # Open audio stream
        stream = self.audio.open(
            format=pyaudio.paInt16,
            channels=self.channels,
            rate=self.sample_rate,
            input=True,
            input_device_index=device_index,
            frames_per_buffer=self.chunk
        )
        
        frames = []
        num_chunks = int(self.sample_rate * self.duration / self.chunk)
        
        try:
            # Record audio
            for i in range(num_chunks):
                data = stream.read(self.chunk, exception_on_overflow=False)
                frames.append(data)
                
                # Progress indicator
                progress = (i + 1) / num_chunks
                bar_length = 30
                filled = int(bar_length * progress)
                bar = '█' * filled + '░' * (bar_length - filled)
                print(f'\r   [{bar}] {progress*100:.0f}%', end='', flush=True)
            
            print('\n')
            
        finally:
            stream.stop_stream()
            stream.close()
        
        # Convert to numpy array
        audio_data = b''.join(frames)
        audio_np = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
        
        # Apply audio processing if enabled
        if process_audio:
            print("   Processing audio...")
            audio_np, metadata = self.audio_processor.process_audio(audio_np, self.sample_rate)
            print(f"   Applied: {', '.join(metadata['processing_steps'])}")
        
        print("✅ Recording complete!\n")
        
        return audio_np
    
    def save_wav(self, audio_data, filename):
        """
        Save audio data to WAV file.
        
        Args:
            audio_data: Numpy array of audio
            filename: Output filename
        """
        # Convert float32 back to int16
        audio_int16 = (audio_data * 32768.0).astype(np.int16)
        
        # Create parent directory if needed
        Path(filename).parent.mkdir(parents=True, exist_ok=True)
        
        # Write WAV file
        with wave.open(filename, 'wb') as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(self.sample_rate)
            wf.writeframes(audio_int16.tobytes())
        
        print(f"💾 Saved to: {filename}")
        print(f"   Duration: {len(audio_data) / self.sample_rate:.2f}s")
        print(f"   Size: {os.path.getsize(filename) / 1024:.1f} KB\n")
    
    def record_multiple(self, num_samples, output_prefix, device_index=None):
        """
        Record multiple wake word samples.
        
        Args:
            num_samples: Number of samples to record
            output_prefix: Output filename prefix
            device_index: Audio device index
            
        Returns:
            List of recorded audio arrays
        """
        samples = []
        
        print(f"📢 Recording {num_samples} samples of your wake word\n")
        print("   Tips:")
        print("   - Speak clearly and naturally")
        print("   - Use consistent pronunciation")
        print("   - Vary your distance from the microphone slightly")
        print("   - Record in the environment where you'll use JARVIS\n")
        
        for i in range(num_samples):
            print(f"=== Sample {i+1}/{num_samples} ===\n")
            
            input("   Press ENTER when ready...")
            
            # Record sample
            audio = self.record_sample(device_index)
            samples.append(audio)
            
            # Save to file
            filename = f"{output_prefix}_{i+1}.wav"
            self.save_wav(audio, filename)
            
            if i < num_samples - 1:
                print("   Get ready for next sample...\n")
        
        print(f"🎉 All {num_samples} samples recorded successfully!")
        return samples
    
    def cleanup(self):
        """Clean up resources"""
        self.audio.terminate()


def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description="Record wake word samples for training"
    )
    
    parser.add_argument(
        '--output', '-o',
        type=str,
        default='samples/wake_word',
        help='Output filename prefix (default: samples/wake_word)'
    )
    
    parser.add_argument(
        '--samples', '-n',
        type=int,
        default=3,
        help='Number of samples to record (default: 3)'
    )
    
    parser.add_argument(
        '--duration', '-d',
        type=float,
        default=2.0,
        help='Recording duration in seconds (default: 2.0)'
    )
    
    parser.add_argument(
        '--sample-rate', '-sr',
        type=int,
        default=16000,
        help='Audio sample rate (default: 16000)'
    )
    
    parser.add_argument(
        '--device', '-D',
        type=int,
        default=None,
        help='Audio device index (default: system default)'
    )
    
    parser.add_argument(
        '--list-devices', '-l',
        action='store_true',
        help='List available audio devices and exit'
    )
    
    parser.add_argument(
        '--no-processing',
        action='store_true',
        help='Disable audio processing (noise reduction, normalization)'
    )
    
    args = parser.parse_args()
    
    # Create recorder
    recorder = WakeWordRecorder(
        sample_rate=args.sample_rate,
        duration=args.duration
    )
    
    try:
        # List devices if requested
        if args.list_devices:
            recorder.list_devices()
            return 0
        
        # Show device info
        if args.device is not None:
            print(f"\n🎤 Using audio device: {args.device}\n")
        else:
            print(f"\n🎤 Using default audio device\n")
        
        # Record samples
        recorder.record_multiple(
            num_samples=args.samples,
            output_prefix=args.output,
            device_index=args.device
        )
        
        # Print next steps
        print("\n📋 Next Steps:\n")
        print("   1. Listen to your recordings to verify quality")
        print("   2. For Porcupine:")
        print("      - Upload to https://console.picovoice.ai/")
        print("      - Train custom wake word model")
        print("   3. For Vosk:")
        print("      - Use recordings to create grammar file")
        print("   4. For Snowboy:")
        print("      - Upload to snowboy training service")
        print("\n   See docs/WAKE_WORD_TRAINING.md for detailed instructions\n")
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Recording cancelled by user")
        return 1
    
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    finally:
        recorder.cleanup()


if __name__ == '__main__':
    sys.exit(main())
