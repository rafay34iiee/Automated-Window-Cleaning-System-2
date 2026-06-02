# Automated Window Cleaning System - ESP32-CAM

A complete Python-based system for autonomous window cleaning using ESP32-CAM for image processing and drone/robot control.

## 🎯 Features

- **Image Capture**: Stream JPEG frames from ESP32-CAM via HTTP
- **Window Detection**: Edge detection + optional YOLOv8 model support
- **Dirt Detection**: Multiple detection methods (basic thresholding, advanced texture analysis)
- **Spray Control**: Serial communication with ESP32 actuator controllers
- **Cleaning Verification**: Automatic re-detection after cleaning to verify success
- **Multi-window Support**: Clean multiple windows in sequence
- **Comprehensive Logging**: Detailed operation tracking and error reporting

## 📋 System Architecture

```
┌─────────────────┐
│  ESP32-CAM      │
│  (Hardware)     │
└────────┬────────┘
         │ HTTP Stream
         ▼
┌─────────────────┐
│  Image Capture  │
│  (get_frame)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Window Detection│
│  (Rectangle)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     Serial Comm
│ Dirt Detection  │────────────────┐
│  (Contours)     │                │
└────────┬────────┘                │
         │                         ▼
         │              ┌──────────────────┐
         └─────────────▶│ Spray Controller │
                        │  (Relay Control) │
                        └──────────────────┘
         ▲
         │
    Verify Loop
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

**Required Libraries:**
- `opencv-python` - Image capture & processing
- `pyserial` - Serial communication with ESP32
- `numpy` - Numerical operations
- `ultralytics` - YOLOv8 (optional, for advanced detection)
- `scikit-image` - Advanced image processing (optional)

### 2. Configure System

Edit `config.py` to match your setup:

```python
# Network
ESP32_CAM_IP = "192.168.4.1"
ESP32_CAM_URL = f"http://{ESP32_CAM_IP}/capture"

# Serial
SERIAL_PORT = "COM4"  # Windows: COMx, Linux: /dev/ttyUSBx
BAUD_RATE = 115200

# Detection
DIRT_THRESHOLD = 180
MIN_DIRT_AREA = 50
```

### 3. Upload Firmware to ESP32

1. Open `esp32_firmware_reference.ino` in Arduino IDE
2. Configure WiFi credentials and pin assignments
3. Upload to ESP32-CAM

### 4. Run the System

**Test individual components:**
```bash
python quick_start.py 1    # Test camera
python quick_start.py 2    # Test serial
python quick_start.py 3    # Window detection
python quick_start.py 4    # Dirt detection
```

**Run full cleaning cycle:**
```bash
python quick_start.py 5    # Single window
python quick_start.py 6    # Multiple windows
python quick_start.py all  # Run all tests
```

### 5. Web Interface (Gradio)

For an interactive web-based control panel:

**Windows:**
```cmd
run_gradio.bat
```

**Linux/Mac:**
```bash
./run_gradio.sh
```

Or manually:
```bash
python app_gradio.py 7860 --share
```

The interface will be available at:
- Local: `http://localhost:7860`
- Public shareable link (when `--share` is used)

Features:
- Live camera feed
- Real-time detection visualization
- Manual control buttons
- Cleaning progress monitoring
- System status dashboard

## 📦 Main Classes

### `ESPCamCapture`
Handles frame acquisition from ESP32-CAM via HTTP

```python
camera = ESPCamCapture("http://192.168.4.1/capture")
frame = camera.get_frame()  # Returns np.ndarray
```

### `WindowDetector`
Detects window region using edge detection or YOLO

```python
detector = WindowDetector()
window_coords = detector.detect_window(frame)  # (x, y, w, h)
```

### `DirtDetector`
Detects dirt spots using thresholding and contour detection

```python
dirt_detector = DirtDetector(config)
dirt_spots = dirt_detector.detect_dirt(window_region)  # List of (x, y, w, h)
```

### `SerialSprayController`
Controls spray and wiper via serial commands

```python
spray = SerialSprayController("COM4", 115200)
spray.connect()
spray.spray_on(duration=1.5)
spray.wiper_on(duration=1.0)
spray.disconnect()
```

### `WindowCleaningSystem`
Main orchestrator combining all components

```python
system = WindowCleaningSystem(config)
system.start()
success = system.clean_window()  # Single window
cleaned = system.clean_multiple_windows(window_count=3)
system.stop()
```

## 🔧 Usage Examples

### Basic Single Window Cleaning
```python
from image_processing import Config, WindowCleaningSystem

config = Config()
system = WindowCleaningSystem(config)

try:
    system.start()
    success = system.clean_window(max_attempts=3)
    print(f"Cleaning {'successful' if success else 'failed'}")
finally:
    system.stop()
```

### Custom Configuration
```python
config = Config(
    ESP32_CAM_URL="http://192.168.1.100/capture",
    SERIAL_PORT="COM3",
    DIRT_THRESHOLD=150,
    MIN_DIRT_AREA=30,
    MAX_RETRIES=5
)
```

### Visualization for Debugging
```python
system = WindowCleaningSystem(config)
system.visualize_detection(save_path="debug_output.jpg")
```

### Window Detection Only (No Cleaning)
```python
from image_processing import ESPCamCapture, WindowDetector

camera = ESPCamCapture(config.ESP32_CAM_URL)
detector = WindowDetector()
detector.detection_method = "edge"  # or "yolo"

frame = camera.get_frame()
window_coords = detector.detect_window(frame)
```

## 🎨 Detection Methods

### Window Detection

**Edge Detection Method** (Default)
- Fast, lightweight
- Works well for clear rectangular windows
- No external dependencies needed

**YOLO Method** (Optional)
- Uses YOLOv8 pretrained model
- More robust to different window shapes
- Requires: `pip install ultralytics`

Switch method:
```python
detector = WindowDetector()
detector.detection_method = "yolo"  # or "edge"
```

### Dirt Detection

**Basic Method** (Default)
- Binary thresholding on grayscale image
- Fast processing
- Adjustable threshold parameter

**Advanced Method** (Optional)
- Texture analysis using Local Binary Patterns
- Better for complex dirt patterns
- Requires: `pip install scikit-image`

```python
dirt_detector = DirtDetector(config)
spots = dirt_detector.detect_dirt_advanced(window_region)
```

## 📊 Configuration Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `ESP32_CAM_URL` | str | `http://192.168.4.1/capture` | Camera stream endpoint |
| `SERIAL_PORT` | str | `COM4` | Serial port for ESP32 |
| `BAUD_RATE` | int | `115200` | Serial baud rate |
| `DIRT_THRESHOLD` | int | `180` | Grayscale threshold (0-255) |
| `MIN_DIRT_AREA` | int | `50` | Minimum pixel area for dirt |
| `MAX_RETRIES` | int | `3` | Failed capture retry attempts |
| `GAUSSIAN_BLUR_KERNEL` | tuple | `(7, 7)` | Blur kernel size |
| `MAX_CLEANING_ATTEMPTS` | int | `3` | Max cleaning loops per window |

## 🔌 Hardware Setup

### ESP32-CAM Pin Configuration
```
SPRAY RELAY    → GPIO 12
WIPER RELAY    → GPIO 13
POWER          → GND & 5V
SERIAL RX      → Pin 3 (ESP32)
SERIAL TX      → Pin 1 (ESP32)
```

### Serial Communication Protocol

**Commands to ESP32:**
```
SPRAY_ON   - Activate spray pump
SPRAY_OFF  - Deactivate spray pump
WIPER_ON   - Activate wiper motor
WIPER_OFF  - Deactivate wiper motor
STATUS     - Get current status
```

**Responses from ESP32:**
```
SPRAY: ON/OFF
WIPER: ON/OFF
```

## 📝 Logging

The system provides detailed logging for debugging:

```
2025-12-03 10:15:42,123 - INFO - Frame captured successfully
2025-12-03 10:15:42,145 - INFO - Window detected at (50, 30) with size 500x400
2025-12-03 10:15:42,200 - INFO - Detected 5 dirt spots
2025-12-03 10:15:43,450 - INFO - Window verified clean!
```

Access logs in the terminal or save to file (configure in `config.py`).

## 🐛 Troubleshooting

### Camera not connecting
```
✗ Failed to capture frame
```
**Solution:**
- Check ESP32-CAM IP address: `ping 192.168.4.1`
- Verify WiFi connection on ESP32
- Update `ESP32_CAM_URL` in config

### Serial port error
```
✗ Failed to connect to serial port COM4
```
**Solution:**
- Check Device Manager for correct COM port
- Ensure ESP32 is plugged in and drivers installed
- Update `SERIAL_PORT` in config

### Window not detected
```
✗ Failed to detect window
```
**Solution:**
- Adjust lighting conditions
- Try `detection_method = "yolo"`
- Lower `MIN_DIRT_AREA` threshold

### Dirt not detected
```
Detected 0 dirt spots
```
**Solution:**
- Adjust `DIRT_THRESHOLD` (try 150-200)
- Reduce `MIN_DIRT_AREA` (try 20-50)
- Try advanced detection method

## 📚 Advanced Usage

### Custom Dirt Detection Algorithm
```python
class CustomDirtDetector(DirtDetector):
    def detect_dirt(self, window_region):
        # Your custom implementation
        pass

detector = CustomDirtDetector(config)
```

### Integration with Drone Flight Controller
```python
# Send cleaning coordinates to autopilot
for dirt_x, dirt_y, _, _ in dirt_spots:
    # Calculate drone position needed
    send_to_autopilot(longitude, latitude, altitude)
```

### Real-time Performance Monitoring
```python
system.dirt_detector.dirt_history  # List of detections over time
system.camera.retry_count           # Connection retry statistics
```

## 📄 File Structure

```
Image processing using ESP-cam/
├── image_processing.py          # Main system implementation
├── config.py                    # Configuration constants
├── requirements.txt             # Python dependencies
├── quick_start.py              # Example usage and testing
├── esp32_firmware_reference.ino # ESP32 firmware template
└── README.md                    # This file
```

## 🤝 Contributing

To extend the system:

1. **Add new detection methods** - Inherit from `DirtDetector`
2. **Custom configurations** - Modify `Config` dataclass
3. **Integration modules** - Create protocol adapters for different flight controllers

## 📋 Future Enhancements

- [ ] Multi-camera support (stereo vision)
- [ ] Machine learning model for improved dirt detection
- [ ] Trajectory planning for drone positioning
- [ ] Real-time performance metrics dashboard
- [ ] Support for different window shapes (curved, circular)
- [ ] Weather-resistant hardware integration

## 🔒 Safety Considerations

- Always test in controlled environment first
- Ensure spray/wiper limits are set correctly
- Monitor system for unexpected behavior
- Implement emergency stop mechanism

## 📞 Support

For issues or questions:
1. Check troubleshooting section above
2. Review log output for error details
3. Test individual components with `quick_start.py`
4. Verify hardware connections and configuration

## 📜 License

MIT License - Feel free to use and modify for your project

---

**Last Updated:** December 3, 2025
**Version:** 1.0.0
