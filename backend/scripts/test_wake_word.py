#!/usr/bin/env python3
"""
Test Custom Wake Word Detection

Interactive testing tool for wake word detection with real-time feedback.
"""

import sys
import os
import time
import argparse
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.wake_word_detector import WakeWordDetector


class WakeWordTester:
    """Test wake word detection"""
    
    def __init__(self, backend="porcupine", model_path=None, sensitivity=0.5):
        """
        Initialize tester.
        
        Args:
            backend: Wake word backend ("porcupine", "vosk", "snowboy")
            model_path: Optional path to custom model
            sensitivity: Detection sensitivity (0.0-1.0)
        """
        self.backend = backend
        self.model_path = model_path
        self.sensitivity = sensitivity
        
        # Statistics
        self.detection_count = 0
        self.last_detection_time = None
        self.detection_times = []
        self.start_time = None
        
        # Initialize detector
        print(f"🔧 Initializing {backend} wake word detector...")
        try:
            self.detector = WakeWordDetector(backend=backend)
            
            if model_path:
                print(f"   Loading model: {model_path}")
                self.detector.load_model(model_path)
            
            if sensitivity:
                self.detector.set_sensitivity(sensitivity)
            
            # Set callback
            self.detector.on_wake_word = self._on_wake_word_detected
            
            print(f"✅ Detector ready!\n")
            
        except Exception as e:
            print(f"❌ Failed to initialize detector: {e}")
            raise
    
    def _on_wake_word_detected(self):
        """Handle wake word detection"""
        now = datetime.now()
        self.detection_count += 1
        
        # Calculate time since last detection
        if self.last_detection_time:
            interval = (now - self.last_detection_time).total_seconds()
            self.detection_times.append(interval)
            interval_str = f"{interval:.1f}s since last"
        else:
            interval_str = "first detection"
        
        self.last_detection_time = now
        
        # Print detection
        timestamp = now.strftime("%H:%M:%S")
        print(f"\n🎤 [{timestamp}] ✅ Wake word detected! (#{self.detection_count}, {interval_str})")
        print(f"   Speak again to test...\n")
    
    def run_interactive_test(self):
        """Run interactive wake word testing"""
        print("=" * 60)
        print("🎤 Wake Word Detection Test")
        print("=" * 60)
        print(f"\nBackend: {self.backend}")
        if self.model_path:
            print(f"Model: {self.model_path}")
        print(f"Sensitivity: {self.sensitivity}")
        print("\n📢 Speak your wake word to test detection")
        print("   Press Ctrl+C to stop and see statistics\n")
        
        # Start detection
        self.start_time = time.time()
        self.detector.start_detection()
        
        try:
            # Keep running
            while True:
                time.sleep(0.1)
                
        except KeyboardInterrupt:
            self._show_statistics()
        
        finally:
            self.detector.stop_detection()
    
    def run_timed_test(self, duration=60):
        """
        Run timed wake word test.
        
        Args:
            duration: Test duration in seconds
        """
        print("=" * 60)
        print(f"🎤 Wake Word Detection Test ({duration}s)")
        print("=" * 60)
        print(f"\nBackend: {self.backend}")
        print(f"Sensitivity: {self.sensitivity}")
        print(f"\n📢 Speak your wake word multiple times")
        print(f"   Test will run for {duration} seconds\n")
        
        # Start detection
        self.start_time = time.time()
        self.detector.start_detection()
        
        try:
            end_time = time.time() + duration
            
            while time.time() < end_time:
                remaining = int(end_time - time.time())
                
                # Show progress
                if remaining % 10 == 0 and remaining > 0:
                    print(f"   {remaining}s remaining... (Detections: {self.detection_count})")
                
                time.sleep(1)
            
            print("\n⏱️  Time's up!")
            self._show_statistics()
            
        except KeyboardInterrupt:
            print("\n\n⚠️  Test interrupted")
            self._show_statistics()
        
        finally:
            self.detector.stop_detection()
    
    def run_accuracy_test(self, trials=10):
        """
        Run accuracy test with manual confirmation.
        
        Args:
            trials: Number of test trials
        """
        print("=" * 60)
        print(f"🎯 Wake Word Accuracy Test ({trials} trials)")
        print("=" * 60)
        print(f"\nBackend: {self.backend}")
        print(f"Sensitivity: {self.sensitivity}")
        print("\n📋 Instructions:")
        print("   1. Press ENTER before speaking")
        print("   2. Speak your wake word clearly")
        print("   3. Confirm if detected correctly\n")
        
        # Start detection
        self.detector.start_detection()
        
        successful = 0
        false_negatives = 0
        latencies = []
        
        try:
            for i in range(trials):
                print(f"\n--- Trial {i+1}/{trials} ---")
                
                # Reset detection flag
                detected = False
                start_time = None
                
                def trial_callback():
                    nonlocal detected, start_time
                    if start_time:
                        latency = time.time() - start_time
                        latencies.append(latency)
                        print(f"   ⚡ Detected! (latency: {latency*1000:.0f}ms)")
                    detected = True
                
                old_callback = self.detector.on_wake_word
                self.detector.on_wake_word = trial_callback
                
                # Wait for user
                input("Press ENTER, then speak your wake word... ")
                start_time = time.time()
                
                # Wait for detection (5 second timeout)
                timeout = time.time() + 5.0
                while time.time() < timeout and not detected:
                    time.sleep(0.1)
                
                # Restore callback
                self.detector.on_wake_word = old_callback
                
                # Check result
                if detected:
                    successful += 1
                    print(f"   ✅ Trial {i+1}: SUCCESS")
                else:
                    false_negatives += 1
                    print(f"   ❌ Trial {i+1}: NOT DETECTED (timeout)")
            
            # Show accuracy results
            print("\n" + "=" * 60)
            print("📊 Accuracy Test Results")
            print("=" * 60)
            print(f"\nTrials: {trials}")
            print(f"Successful: {successful} ({successful/trials*100:.1f}%)")
            print(f"False Negatives: {false_negatives} ({false_negatives/trials*100:.1f}%)")
            
            if latencies:
                import statistics
                print(f"\nLatency Statistics:")
                print(f"  Average: {statistics.mean(latencies)*1000:.0f}ms")
                print(f"  Min: {min(latencies)*1000:.0f}ms")
                print(f"  Max: {max(latencies)*1000:.0f}ms")
                print(f"  Median: {statistics.median(latencies)*1000:.0f}ms")
            
            # Recommendations
            print(f"\n💡 Recommendations:")
            if false_negatives / trials > 0.3:
                print("   - Increase sensitivity (currently {self.sensitivity})")
                print("   - Speak louder or closer to microphone")
                print("   - Check background noise levels")
            elif successful == trials:
                print("   - Excellent! Wake word detection is working well")
                print("   - Consider testing with background noise")
            
        except KeyboardInterrupt:
            print("\n\n⚠️  Test interrupted")
        
        finally:
            self.detector.stop_detection()
    
    def _show_statistics(self):
        """Show detection statistics"""
        elapsed = time.time() - self.start_time if self.start_time else 0
        
        print("\n" + "=" * 60)
        print("📊 Test Statistics")
        print("=" * 60)
        print(f"\nTotal detections: {self.detection_count}")
        print(f"Test duration: {elapsed:.1f}s")
        
        if self.detection_count > 0:
            print(f"Detection rate: {self.detection_count / (elapsed / 60):.1f} per minute")
            
            if len(self.detection_times) > 0:
                import statistics
                print(f"\nTime between detections:")
                print(f"  Average: {statistics.mean(self.detection_times):.1f}s")
                print(f"  Min: {min(self.detection_times):.1f}s")
                print(f"  Max: {max(self.detection_times):.1f}s")
        
        print(f"\nBackend: {self.backend}")
        print(f"Sensitivity: {self.sensitivity}")


def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description="Test wake word detection"
    )
    
    parser.add_argument(
        'backend',
        type=str,
        nargs='?',
        default='porcupine',
        choices=['porcupine', 'vosk', 'snowboy', 'auto'],
        help='Wake word backend (default: porcupine)'
    )
    
    parser.add_argument(
        '--model', '-m',
        type=str,
        default=None,
        help='Path to custom wake word model'
    )
    
    parser.add_argument(
        '--sensitivity', '-s',
        type=float,
        default=0.5,
        help='Detection sensitivity 0.0-1.0 (default: 0.5)'
    )
    
    parser.add_argument(
        '--mode',
        type=str,
        default='interactive',
        choices=['interactive', 'timed', 'accuracy'],
        help='Test mode (default: interactive)'
    )
    
    parser.add_argument(
        '--duration', '-d',
        type=int,
        default=60,
        help='Duration for timed test in seconds (default: 60)'
    )
    
    parser.add_argument(
        '--trials', '-t',
        type=int,
        default=10,
        help='Number of trials for accuracy test (default: 10)'
    )
    
    args = parser.parse_args()
    
    try:
        # Create tester
        tester = WakeWordTester(
            backend=args.backend,
            model_path=args.model,
            sensitivity=args.sensitivity
        )
        
        # Run test based on mode
        if args.mode == 'interactive':
            tester.run_interactive_test()
        elif args.mode == 'timed':
            tester.run_timed_test(duration=args.duration)
        elif args.mode == 'accuracy':
            tester.run_accuracy_test(trials=args.trials)
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Test cancelled by user")
        return 1
    
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
