"""
Calibration and Testing Utility
Use this to fine-tune detection parameters for your specific setup
"""

import cv2
import numpy as np
from image_processing import ESPCamCapture, WindowDetector, DirtDetector, Config
import time


class CalibrationTool:
    """Interactive calibration for detection parameters"""
    
    def __init__(self, config: Config):
        self.config = config
        self.camera = ESPCamCapture(config.ESP32_CAM_URL)
        self.window_detector = WindowDetector()
        self.dirt_detector = DirtDetector(config)
        
    def calibrate_dirt_threshold(self):
        """
        Interactive calibration for dirt detection threshold
        Allows adjustment of threshold parameter for optimal dirt detection
        """
        print("\n" + "="*60)
        print("DIRT THRESHOLD CALIBRATION")
        print("="*60)
        print("Adjusting the threshold helps identify dirt spots accurately")
        print("Lower threshold = more sensitivity (detects smaller dirt)")
        print("Higher threshold = less sensitivity (only major dirt)")
        print("\nCapturing frame...")
        
        frame = self.camera.get_frame()
        if frame is None:
            print("Failed to capture frame")
            return
        
        # Detect window
        window_coords = self.window_detector.detect_window(frame)
        if not window_coords:
            print("Could not detect window. Using full frame.")
            window_region = frame
        else:
            x, y, w, h = window_coords
            window_region = frame[y:y+h, x:x+w]
        
        # Test different thresholds
        thresholds = [100, 150, 180, 200, 220]
        
        print("\nTesting different thresholds:")
        print("-" * 60)
        
        for threshold in thresholds:
            # Temporarily set threshold
            old_threshold = self.dirt_detector.config.DIRT_THRESHOLD
            self.dirt_detector.config.DIRT_THRESHOLD = threshold
            
            dirt_spots = self.dirt_detector.detect_dirt(window_region)
            
            print(f"Threshold {threshold:3d}: Found {len(dirt_spots):2d} dirt spots")
            
            # Show spots with this threshold
            if dirt_spots:
                print(f"              ", end="")
                for i, (x, y, w, h) in enumerate(dirt_spots[:3]):
                    print(f"[Spot {i+1}: {w}x{h}px] ", end="")
                if len(dirt_spots) > 3:
                    print(f"... +{len(dirt_spots)-3} more", end="")
                print()
            
            self.dirt_detector.config.DIRT_THRESHOLD = old_threshold
        
        print("-" * 60)
        print("\nRecommendation: Choose the threshold that best separates")
        print("dirt from clean areas without excessive noise.")
        
        user_input = input("\nEnter your chosen threshold (or press Enter to skip): ")
        if user_input.isdigit():
            self.config.DIRT_THRESHOLD = int(user_input)
            print(f"✓ Threshold set to {self.config.DIRT_THRESHOLD}")
            return True
        
        return False
    
    def calibrate_min_dirt_area(self):
        """Calibrate minimum dirt area parameter"""
        print("\n" + "="*60)
        print("MINIMUM DIRT AREA CALIBRATION")
        print("="*60)
        print("This filter removes very small noise/artifacts")
        print("Lower = detect tiny dust particles")
        print("Higher = only detect significant dirt")
        
        frame = self.camera.get_frame()
        if frame is None:
            print("Failed to capture frame")
            return False
        
        window_coords = self.window_detector.detect_window(frame)
        if not window_coords:
            window_region = frame
        else:
            x, y, w, h = window_coords
            window_region = frame[y:y+h, x:x+w]
        
        areas = [10, 25, 50, 75, 100, 150]
        
        print("\nTesting different minimum areas:")
        print("-" * 60)
        
        for area in areas:
            old_area = self.dirt_detector.config.MIN_DIRT_AREA
            self.dirt_detector.config.MIN_DIRT_AREA = area
            
            dirt_spots = self.dirt_detector.detect_dirt(window_region)
            
            print(f"Min Area {area:3d}px: Found {len(dirt_spots):2d} dirt spots")
            
            self.dirt_detector.config.MIN_DIRT_AREA = old_area
        
        print("-" * 60)
        user_input = input("\nEnter your chosen minimum area (or press Enter to skip): ")
        if user_input.isdigit():
            self.config.MIN_DIRT_AREA = int(user_input)
            print(f"✓ Minimum area set to {self.config.MIN_DIRT_AREA}")
            return True
        
        return False
    
    def test_detection_speed(self, num_frames: int = 10):
        """Measure detection performance"""
        print("\n" + "="*60)
        print(f"PERFORMANCE TEST ({num_frames} frames)")
        print("="*60)
        
        times = {
            'capture': [],
            'window_detection': [],
            'dirt_detection': [],
            'total': []
        }
        
        for i in range(num_frames):
            print(f"\nFrame {i+1}/{num_frames}...")
            
            # Capture
            t0 = time.time()
            frame = self.camera.get_frame()
            times['capture'].append(time.time() - t0)
            
            if frame is None:
                print("  Failed to capture")
                continue
            
            # Window detection
            t0 = time.time()
            window_coords = self.window_detector.detect_window(frame)
            times['window_detection'].append(time.time() - t0)
            
            if not window_coords:
                print("  Window not detected")
                continue
            
            # Dirt detection
            x, y, w, h = window_coords
            window_region = frame[y:y+h, x:x+w]
            
            t0 = time.time()
            dirt_spots = self.dirt_detector.detect_dirt(window_region)
            times['dirt_detection'].append(time.time() - t0)
            
            total_time = sum([times['capture'][-1], times['window_detection'][-1], 
                            times['dirt_detection'][-1]])
            times['total'].append(total_time)
            
            print(f"  Dirt spots found: {len(dirt_spots)}")
            print(f"  Time: {total_time*1000:.1f}ms")
        
        # Statistics
        print("\n" + "-"*60)
        print("PERFORMANCE SUMMARY")
        print("-"*60)
        
        for operation, timings in times.items():
            if timings:
                avg = np.mean(timings) * 1000
                std = np.std(timings) * 1000
                min_t = np.min(timings) * 1000
                max_t = np.max(timings) * 1000
                
                print(f"\n{operation.upper()}")
                print(f"  Average: {avg:.2f}ms")
                print(f"  Std Dev: {std:.2f}ms")
                print(f"  Min:     {min_t:.2f}ms")
                print(f"  Max:     {max_t:.2f}ms")
                
                if operation == 'total':
                    fps = 1.0 / (avg / 1000)
                    print(f"  FPS:     {fps:.1f}")
    
    def test_reliability(self, num_frames: int = 20):
        """Test detection reliability over multiple frames"""
        print("\n" + "="*60)
        print(f"RELIABILITY TEST ({num_frames} frames)")
        print("="*60)
        
        stats = {
            'captures': 0,
            'windows_detected': 0,
            'dirt_detected': 0,
            'failed': 0
        }
        
        for i in range(num_frames):
            frame = self.camera.get_frame()
            
            if frame is None:
                stats['failed'] += 1
                print(f"Frame {i+1}: ✗ Capture failed")
                continue
            
            stats['captures'] += 1
            
            window_coords = self.window_detector.detect_window(frame)
            if not window_coords:
                print(f"Frame {i+1}: ✗ No window detected")
                continue
            
            stats['windows_detected'] += 1
            
            x, y, w, h = window_coords
            window_region = frame[y:y+h, x:x+w]
            
            dirt_spots = self.dirt_detector.detect_dirt(window_region)
            if dirt_spots:
                stats['dirt_detected'] += 1
                print(f"Frame {i+1}: ✓ {len(dirt_spots)} dirt spots")
            else:
                print(f"Frame {i+1}: ✓ Clean")
            
            time.sleep(0.5)  # Small delay between frames
        
        # Results
        print("\n" + "-"*60)
        print("RELIABILITY SUMMARY")
        print("-"*60)
        
        capture_rate = (stats['captures'] / num_frames) * 100
        window_rate = (stats['windows_detected'] / max(stats['captures'], 1)) * 100
        
        print(f"Successful captures: {stats['captures']}/{num_frames} ({capture_rate:.1f}%)")
        print(f"Windows detected:    {stats['windows_detected']}/{stats['captures']} ({window_rate:.1f}%)")
        print(f"Frames with dirt:    {stats['dirt_detected']}/{stats['windows_detected']}")
        print(f"Failed:              {stats['failed']}")
        
        if capture_rate < 80:
            print("\n⚠ Warning: Low capture rate - check WiFi connection")
        if window_rate < 80:
            print("⚠ Warning: Low window detection rate - adjust lighting or parameters")
    
    def interactive_calibration(self):
        """Run full interactive calibration"""
        print("\n" + "="*70)
        print(" INTERACTIVE CALIBRATION TOOL ".center(70))
        print("="*70)
        
        options = [
            ("Calibrate dirt threshold", self.calibrate_dirt_threshold),
            ("Calibrate minimum dirt area", self.calibrate_min_dirt_area),
            ("Test detection speed", lambda: self.test_detection_speed(10)),
            ("Test reliability", lambda: self.test_reliability(20)),
            ("Save configuration", None),
            ("Exit", None)
        ]
        
        while True:
            print("\n" + "-"*70)
            print("MENU")
            print("-"*70)
            for i, (name, _) in enumerate(options, 1):
                print(f"{i}. {name}")
            
            choice = input("\nSelect option (1-6): ").strip()
            
            if choice == "5":
                self.save_config()
            elif choice == "6":
                break
            elif choice.isdigit() and 1 <= int(choice) <= 4:
                func = options[int(choice)-1][1]
                try:
                    func()
                except Exception as e:
                    print(f"Error: {e}")
            else:
                print("Invalid option")
    
    def save_config(self):
        """Save current configuration"""
        print("\nConfiguration Summary:")
        print(f"  ESP32_CAM_URL: {self.config.ESP32_CAM_URL}")
        print(f"  DIRT_THRESHOLD: {self.config.DIRT_THRESHOLD}")
        print(f"  MIN_DIRT_AREA: {self.config.MIN_DIRT_AREA}")
        print("\nUpdate config.py with these values to save changes")


def main():
    print("\n" + "="*70)
    print(" WINDOW CLEANING SYSTEM - CALIBRATION TOOL ".center(70))
    print("="*70)
    
    config = Config()
    tool = CalibrationTool(config)
    
    try:
        tool.interactive_calibration()
    except KeyboardInterrupt:
        print("\n\nCalibration cancelled by user")
    except Exception as e:
        print(f"\nError: {e}")
    finally:
        print("\nCalibration tool closed")


if __name__ == "__main__":
    main()
