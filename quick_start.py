"""
Quick Start Examples for Window Cleaning System
Run this file to test different scenarios
"""

from image_processing import (
    Config, WindowCleaningSystem, ESPCamCapture,
    WindowDetector, DirtDetector, SerialSprayController
)
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_1_test_camera():
    """Example 1: Test camera connection and capture"""
    print("\n" + "="*60)
    print("EXAMPLE 1: Testing Camera Connection")
    print("="*60)
    
    config = Config()
    camera = ESPCamCapture(config.ESP32_CAM_URL)
    
    frame = camera.get_frame()
    if frame is not None:
        print(f"✓ Frame captured successfully: {frame.shape}")
        return True
    else:
        print("✗ Failed to capture frame")
        return False


def example_2_test_serial():
    """Example 2: Test serial connection to ESP32"""
    print("\n" + "="*60)
    print("EXAMPLE 2: Testing Serial Connection")
    print("="*60)
    
    config = Config()
    spray = SerialSprayController(config.SERIAL_PORT, config.BAUD_RATE)
    
    if spray.connect():
        print("✓ Serial connection successful")
        # Test commands
        spray.send_command("STATUS")
        spray.disconnect()
        return True
    else:
        print("✗ Failed to connect to serial port")
        print(f"  Check if ESP32 is connected to {config.SERIAL_PORT}")
        return False


def example_3_window_detection():
    """Example 3: Detect window region"""
    print("\n" + "="*60)
    print("EXAMPLE 3: Window Detection")
    print("="*60)
    
    config = Config()
    camera = ESPCamCapture(config.ESP32_CAM_URL)
    detector = WindowDetector()
    
    frame = camera.get_frame()
    if frame is None:
        print("✗ Failed to capture frame")
        return False
    
    window_coords = detector.detect_window(frame)
    if window_coords:
        x, y, w, h = window_coords
        print(f"✓ Window detected at position ({x}, {y})")
        print(f"  Size: {w}x{h} pixels")
        return True
    else:
        print("✗ No window detected")
        return False


def example_4_dirt_detection():
    """Example 4: Detect dirt on window"""
    print("\n" + "="*60)
    print("EXAMPLE 4: Dirt Detection")
    print("="*60)
    
    config = Config()
    camera = ESPCamCapture(config.ESP32_CAM_URL)
    detector = WindowDetector()
    dirt_detector = DirtDetector(config)
    
    frame = camera.get_frame()
    if frame is None:
        print("✗ Failed to capture frame")
        return False
    
    window_coords = detector.detect_window(frame)
    if not window_coords:
        print("✗ No window detected")
        return False
    
    x, y, w, h = window_coords
    window_region = frame[y:y+h, x:x+w]
    
    dirt_spots = dirt_detector.detect_dirt(window_region)
    print(f"✓ Dirt detection completed")
    print(f"  Found {len(dirt_spots)} dirt spots")
    
    for i, (dx, dy, dw, dh) in enumerate(dirt_spots):
        print(f"  Spot {i+1}: Position ({dx}, {dy}), Size {dw}x{dh}")
    
    return len(dirt_spots) >= 0


def example_5_single_window_cleaning():
    """Example 5: Clean a single window"""
    print("\n" + "="*60)
    print("EXAMPLE 5: Single Window Cleaning (Full Cycle)")
    print("="*60)
    
    config = Config()
    system = WindowCleaningSystem(config)
    
    try:
        if not system.start():
            print("✗ Failed to start system")
            return False
        
        print("Starting cleaning cycle...")
        success = system.clean_window(max_attempts=3)
        
        if success:
            print("✓ Window cleaning completed successfully!")
        else:
            print("✗ Window cleaning failed - dirt remains")
        
        return success
        
    finally:
        system.stop()


def example_6_multiple_windows():
    """Example 6: Clean multiple windows"""
    print("\n" + "="*60)
    print("EXAMPLE 6: Multiple Windows Cleaning")
    print("="*60)
    
    config = Config()
    system = WindowCleaningSystem(config)
    
    try:
        if not system.start():
            print("✗ Failed to start system")
            return False
        
        num_windows = 3
        print(f"Starting to clean {num_windows} windows...")
        cleaned = system.clean_multiple_windows(window_count=num_windows)
        
        print(f"✓ Completed: {cleaned}/{num_windows} windows cleaned successfully")
        return cleaned == num_windows
        
    finally:
        system.stop()


def example_7_visualization():
    """Example 7: Visualize detection (for debugging)"""
    print("\n" + "="*60)
    print("EXAMPLE 7: Detection Visualization")
    print("="*60)
    
    config = Config()
    system = WindowCleaningSystem(config)
    
    if system.visualize_detection(save_path="detection_output.jpg"):
        print("✓ Visualization completed")
        print("  Saved to: detection_output.jpg")
        return True
    else:
        print("✗ Visualization failed")
        return False


def example_8_custom_config():
    """Example 8: Using custom configuration"""
    print("\n" + "="*60)
    print("EXAMPLE 8: Custom Configuration")
    print("="*60)
    
    # Customize configuration
    config = Config(
        ESP32_CAM_URL="http://192.168.1.100/capture",  # Different IP
        SERIAL_PORT="COM3",  # Different COM port
        DIRT_THRESHOLD=150,  # Stricter dirt detection
        MIN_DIRT_AREA=30,    # Detect smaller dirt spots
        MAX_RETRIES=5        # More retry attempts
    )
    
    system = WindowCleaningSystem(config)
    
    print("✓ Custom configuration applied:")
    print(f"  Camera URL: {config.ESP32_CAM_URL}")
    print(f"  Serial Port: {config.SERIAL_PORT}")
    print(f"  Dirt Threshold: {config.DIRT_THRESHOLD}")
    print(f"  Min Dirt Area: {config.MIN_DIRT_AREA}")
    print(f"  Max Retries: {config.MAX_RETRIES}")
    
    return True


def run_all_examples():
    """Run all examples in sequence"""
    print("\n" + "="*70)
    print(" WINDOW CLEANING SYSTEM - QUICK START EXAMPLES ".center(70))
    print("="*70)
    
    examples = [
        ("Camera Test", example_1_test_camera),
        ("Serial Connection Test", example_2_test_serial),
        ("Window Detection", example_3_window_detection),
        ("Dirt Detection", example_4_dirt_detection),
        ("Single Window Cleaning", example_5_single_window_cleaning),
        ("Multiple Windows Cleaning", example_6_multiple_windows),
        ("Visualization", example_7_visualization),
        ("Custom Configuration", example_8_custom_config),
    ]
    
    results = {}
    
    for name, example_func in examples:
        try:
            result = example_func()
            results[name] = "✓ PASS" if result else "✗ FAIL"
        except Exception as e:
            logger.error(f"Error in {name}: {e}")
            results[name] = f"✗ ERROR: {str(e)[:30]}"
    
    # Summary
    print("\n" + "="*70)
    print(" TEST SUMMARY ".center(70))
    print("="*70)
    
    for name, result in results.items():
        print(f"{name:<35} {result}")
    
    print("="*70)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        example_num = sys.argv[1]
        examples = {
            "1": example_1_test_camera,
            "2": example_2_test_serial,
            "3": example_3_window_detection,
            "4": example_4_dirt_detection,
            "5": example_5_single_window_cleaning,
            "6": example_6_multiple_windows,
            "7": example_7_visualization,
            "8": example_8_custom_config,
            "all": run_all_examples,
        }
        
        if example_num in examples:
            examples[example_num]()
        else:
            print(f"Unknown example: {example_num}")
            print("Available: 1-8, or 'all'")
    else:
        print("Usage: python quick_start.py [1-8|all]")
        print("\nExamples:")
        print("  1 - Test camera connection")
        print("  2 - Test serial connection")
        print("  3 - Window detection")
        print("  4 - Dirt detection")
        print("  5 - Single window cleaning")
        print("  6 - Multiple windows cleaning")
        print("  7 - Visualization")
        print("  8 - Custom configuration")
        print("  all - Run all tests")
        print("\nExample: python quick_start.py 1")
