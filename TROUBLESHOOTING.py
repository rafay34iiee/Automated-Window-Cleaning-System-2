"""
TROUBLESHOOTING GUIDE
Comprehensive solutions for common issues
"""

# ============================================================================
# TROUBLESHOOTING GUIDE - WINDOW CLEANING SYSTEM
# ============================================================================

"""
TABLE OF CONTENTS:
1. Installation Issues
2. Hardware Connection Problems
3. Image Capture Issues
4. Detection Problems
5. Serial Communication Errors
6. Performance Issues
7. Cleaning Cycle Failures
"""


# ============================================================================
# 1. INSTALLATION ISSUES
# ============================================================================

"""
PROBLEM: ModuleNotFoundError when importing libraries
SOLUTION:
  a) Install all required packages:
     pip install -r requirements.txt
  
  b) Verify installation:
     python -c "import cv2; import numpy; import serial; print('OK')"
  
  c) Use specific Python version (3.8+):
     python --version
  
  d) Create virtual environment:
     python -m venv venv
     venv\Scripts\activate  # Windows
     pip install -r requirements.txt
"""

"""
PROBLEM: opencv-python installation fails
SOLUTION:
  a) Update pip:
     python -m pip install --upgrade pip
  
  b) Install specific OpenCV version:
     pip install opencv-python==4.8.1.78
  
  c) On Windows, may need Visual C++ redistributables
  
  d) Try prebuilt wheel:
     pip install --only-binary :all: opencv-python
"""

"""
PROBLEM: pyserial not working
SOLUTION:
  a) Install:
     pip install pyserial==3.5
  
  b) Verify port access (Windows):
     - Device Manager > Ports (COM & LPT)
     - Check for yellow warnings
     - Install USB driver if needed
  
  c) On Linux, add user to group:
     sudo usermod -a -G dialout $USER
     sudo usermod -a -G tty $USER
"""


# ============================================================================
# 2. HARDWARE CONNECTION PROBLEMS
# ============================================================================

"""
PROBLEM: Camera not connecting (timeout error)
SYMPTOMS:
  urllib.request.urlopen(url) times out
  "Connection refused" or "No such host"

SOLUTIONS:
  1) Check WiFi connection:
     - ESP32-CAM should create "esp32-cam" WiFi network
     - Or connect to same network as computer
     - Check signal strength
  
  2) Verify IP address:
     - Default: http://192.168.4.1/capture
     - Check ESP32 serial output for actual IP
     - Ping ESP32: ping 192.168.4.1
  
  3) Check firmware:
     - Upload latest ESP32-CAM sketch
     - Verify camera pins match your board
     - Check power supply (5V, minimum 500mA)
  
  4) Update config.py:
     ESP32_CAM_URL = "http://192.168.4.1/capture"
     # Or correct IP if different
  
  5) Test with curl/browser:
     - Open http://192.168.4.1/capture in browser
     - Should show JPEG image
     - If not, firmware issue
  
  6) Power cycle:
     - Unplug ESP32 for 10 seconds
     - Plug back in
     - Wait 5 seconds for boot
     - Try again
"""

"""
PROBLEM: Serial port not found
SYMPTOMS:
  "port not found", "serial port in use", "permission denied"

SOLUTIONS:
  1) Find correct COM port (Windows):
     # In PowerShell
     Get-SerialPort
     # Or check Device Manager
  
  2) Update config.py:
     SERIAL_PORT = "COM3"  # Change to correct port
  
  3) Free busy port:
     - Close Arduino IDE
     - Close other Python sessions
     - Restart computer if needed
  
  4) Linux: Allow non-root access:
     sudo chmod 666 /dev/ttyUSB0
     # Or add user to group:
     sudo usermod -a -G dialout $USER
  
  5) Check cable:
     - Try different USB cable
     - Try different USB port
     - Verify ESP32 powers on when connected
  
  6) Update drivers:
     - Download CH340 driver (common ESP32 chip)
     - Install and restart
     - Check Device Manager again
"""

"""
PROBLEM: Serial connection established but no response
SYMPTOMS:
  connect() succeeds, but commands not working
  No response from ESP32

SOLUTIONS:
  1) Check baud rate matches firmware:
     config.BAUD_RATE = 115200  # Most common
     # Check your ESP32 firmware
  
  2) Verify command format:
     - Commands must end with newline
     - Check esp32_firmware_reference.ino
     - Common: "SPRAY_ON\n"
  
  3) Add delays after connect:
     ser.connect()
     time.sleep(2)  # Let ESP32 stabilize
  
  4) Monitor serial output:
     # Use Arduino Serial Monitor
     # Set to 115200 baud
     # Check what ESP32 is sending
  
  5) Test with simple command:
     ser.write(b'STATUS\n')
     response = ser.readline()
     print(response)
"""


# ============================================================================
# 3. IMAGE CAPTURE ISSUES
# ============================================================================

"""
PROBLEM: Black/empty frames
SYMPTOMS:
  Frame captured but image is all black or garbage data

SOLUTIONS:
  1) Check lighting:
     - Ensure adequate lighting (>100 lux)
     - Avoid direct sunlight
     - Use diffuse lighting
  
  2) Clean camera lens:
     - Gently wipe with soft cloth
     - Check for dust/scratches
  
  3) Adjust camera exposure:
     # Add to ESP32 firmware
     sensor_t * s = esp_camera_sensor_get();
     s->set_gain_ctrl(s, 1);      // Enable gain control
     s->set_exposure_ctrl(s, 1);  // Enable exposure control
     s->set_awb_gain(s, 1);       // Enable AWB
  
  4) Test with browser first:
     - Open http://192.168.4.1/capture
     - See if image is visible
     - If not, camera firmware issue
  
  5) Check camera module:
     - Is camera ribbon properly seated?
     - Try different camera module
     - Check for physical damage
"""

"""
PROBLEM: Blurry or out-of-focus images
SYMPTOMS:
  Captured images are not sharp

SOLUTIONS:
  1) Manual focus adjustment:
     - OV2640 camera has mechanical focus
     - Adjust lens ring carefully
     - Use distant object for focus
  
  2) Check frame rate:
     - Reduce resolution in firmware
     - Increase frame wait time
  
  3) Steady mount:
     - Ensure camera is firmly mounted
     - No vibration from motors
     - Check if movement while capturing
"""

"""
PROBLEM: Frame capture very slow
SYMPTOMS:
  get_frame() takes 5+ seconds

SOLUTIONS:
  1) Check WiFi signal:
     - Move closer to router
     - Check signal strength (-50dBm or better)
     - Use 2.4GHz not 5GHz
  
  2) Reduce image quality in firmware:
     config.jpeg_quality = 15;  // 0-63, higher = better quality
     # Increasing this may reduce speed
  
  3) Check bandwidth:
     - Other devices using network
     - Try offline (direct connection)
  
  4) Reduce timeout:
     img_resp = urllib.request.urlopen(url, timeout=3)  # Default 5
"""


# ============================================================================
# 4. DETECTION PROBLEMS
# ============================================================================

"""
PROBLEM: Window not detected
SYMPTOMS:
  detect_window() returns None
  "No window detected" message

SOLUTIONS:
  1) Edge detection method (default):
     - Requires clear window boundaries
     - Adjust Canny threshold (50, 150)
     - Ensure good contrast
  
  2) Try YOLO detection:
     detector.detection_method = "yolo"
     # More robust but slower
     # Requires: pip install ultralytics
  
  3) Adjust window size minimum:
     # In code:
     min_size = 50  # pixels (decrease to detect smaller windows)
  
  4) Improve image quality:
     - Better lighting
     - Closer to window
     - Higher resolution
  
  5) Visualize detection:
     system.visualize_detection("debug.jpg")
     # See what's being detected
"""

"""
PROBLEM: False window detections
SYMPTOMS:
  Detecting non-window objects as windows
  Inconsistent detections

SOLUTIONS:
  1) Use YOLO method:
     detector.detection_method = "yolo"
     # Better at distinguishing windows from other rectangles
  
  2) Filter by aspect ratio:
     # Add to WindowDetector.detect_window_edge_method():
     aspect_ratio = w / h
     if 0.5 < aspect_ratio < 2.0:  # Reasonable window ratio
         return (x, y, w, h)
  
  3) Increase minimum size:
     min_size = 200  # Larger minimum
  
  4) Manual ROI selection:
     # Specify window region manually
     window_region = frame[100:500, 100:600]
"""

"""
PROBLEM: Dirt not detected / Too many false dirt spots
SYMPTOMS:
  detect_dirt() returns 0 spots when there's dirt
  OR returns hundreds of noise spots

SOLUTIONS:
  1) Adjust DIRT_THRESHOLD:
     - Lower (100-150) = more sensitive
     - Higher (200-240) = less sensitive
     - Test with calibration.py
  
     config.DIRT_THRESHOLD = 180  # Default
  
  2) Adjust MIN_DIRT_AREA:
     - Lower (20-30) = detect small dust
     - Higher (100+) = only major dirt
     
     config.MIN_DIRT_AREA = 50  # Default
  
  3) Adjust Gaussian blur:
     - Larger kernel = more smoothing
     - Reduce noise
     
     config.GAUSSIAN_BLUR_KERNEL = (7, 7)
  
  4) Try advanced detection:
     spots = dirt_detector.detect_dirt_advanced(window_region)
     # Uses texture analysis
  
  5) Check window region:
     # Ensure only window is in region
     x, y, w, h = window_coords
     window_region = frame[y:y+h, x:x+w]
  
  6) Run calibration tool:
     python calibration.py
     # Interactive parameter tuning
"""

"""
PROBLEM: Detection works but very slow
SYMPTOMS:
  Single cycle takes >10 seconds

SOLUTIONS:
  1) Profile code:
     import time
     t = time.time()
     spots = dirt_detector.detect_dirt(region)
     print(f"Time: {time.time()-t}s")
  
  2) Switch to basic detection:
     # Avoid advanced detection if slow
     spots = dirt_detector.detect_dirt(region)
     # Not detect_dirt_advanced
  
  3) Reduce image size:
     # In config
     FRAME_WIDTH = 320
     FRAME_HEIGHT = 240
  
  4) Optimize parameters:
     - Larger Gaussian blur kernel (faster)
     - Stricter threshold (fewer contours)
"""


# ============================================================================
# 5. SERIAL COMMUNICATION ERRORS
# ============================================================================

"""
PROBLEM: Spray not activating
SYMPTOMS:
  send_command() returns True but no relay activation
  Spray pump doesn't turn on

SOLUTIONS:
  1) Check relay wiring:
     - Verify relay connected to GPIO 12 (or configured pin)
     - Check for loose connections
     - Measure voltage on relay pin with multimeter
  
  2) Test relay directly:
     # Write simple sketch to toggle GPIO
     pinMode(12, OUTPUT);
     digitalWrite(12, HIGH);
     delay(1000);
     digitalWrite(12, LOW);
  
  3) Check power to pump:
     - 12V pump needs separate power
     - Relay only switches logic signal
     - Check pump ground is connected
  
  4) Serial command not being received:
     # Add serial echo in ESP32 firmware
     Serial.println(command);  // Echo back
     # Check if received
  
  5) Baud rate mismatch:
     # Verify in firmware and Python
     config.BAUD_RATE = 115200
"""

"""
PROBLEM: Random serial communication failures
SYMPTOMS:
  Commands sometimes work, sometimes fail
  Occasional "write error" messages

SOLUTIONS:
  1) Add delay after connect:
     ser.connect()
     time.sleep(2)
  
  2) Increase timeout:
     self.ser = serial.Serial(..., timeout=3)
  
  3) Add error handling:
     try:
         ser.write(command.encode())
     except serial.SerialException as e:
         print(f"Error: {e}")
  
  4) Verify cable quality:
     - High-quality USB cable
     - Shielded serial cable if long
     - Avoid USB hubs
  
  5) Check for serial buffer overflow:
     # In firmware
     while (Serial.available()) {
         Serial.read();  // Flush buffer
     }
"""


# ============================================================================
# 6. PERFORMANCE ISSUES
# ============================================================================

"""
PROBLEM: System too slow for real-time use
SYMPTOMS:
  Takes >30 seconds per window cycle

SOLUTIONS:
  1) Profile each stage:
     t_capture = time.time()
     frame = camera.get_frame()
     print(f"Capture: {time.time()-t_capture}s")
  
  2) Common slow stages:
     - Frame capture (WiFi) - move closer to router
     - Window detection (YOLO) - use edge method
     - Dirt detection (advanced) - use basic method
  
  3) Optimize capture:
     - Reduce frame size (320x240 instead of 640x480)
     - Increase JPEG compression (lower quality)
  
  4) Optimize detection:
     - Use edge detection not YOLO
     - Increase Gaussian blur kernel
     - Increase MIN_DIRT_AREA threshold
  
  5) Use threading (advanced):
     import threading
     # Capture frames in background thread
"""

"""
PROBLEM: Memory usage grows over time
SYMPTOMS:
  Memory leak, system slows down after hours
  Process uses >500MB

SOLUTIONS:
  1) Release frame data:
     frame = None  # Explicitly
     del frame
  
  2) Check for circular references:
     # Ensure objects don't reference each other
  
  3) Limit history:
     dirt_detector.dirt_history = dirt_detector.dirt_history[-100:]
  
  4) Restart periodically:
     # Graceful restart after N cycles
     if cycle_count > 1000:
         system.stop()
         system.start()
         cycle_count = 0
"""


# ============================================================================
# 7. CLEANING CYCLE FAILURES
# ============================================================================

"""
PROBLEM: Cleaning stops unexpectedly
SYMPTOMS:
  clean_window() exits early
  Exception raised

SOLUTIONS:
  1) Check error logs:
     - Examine console output
     - Check log file for errors
  
  2) Most common causes:
     a) Frame capture failed
        - Check WiFi connection
        - Increase MAX_RETRIES
     
     b) Serial connection lost
        - Check USB cable
        - Reconnect and restart
     
     c) Window not detected
        - Adjust lighting
        - Try YOLO detection
  
  3) Add exception handling:
     try:
         system.clean_window()
     except Exception as e:
         logger.error(f"Cleaning failed: {e}")
"""

"""
PROBLEM: Window marked as clean but still has dirt
SYMPTOMS:
  verify_cleaning() returns True but visual inspection shows dirt
  System stops cleaning prematurely

SOLUTIONS:
  1) Lower DIRT_THRESHOLD:
     config.DIRT_THRESHOLD = 150  # More sensitive
  
  2) Increase MAX_CLEANING_ATTEMPTS:
     system.clean_window(max_attempts=5)
  
  3) Check lighting consistency:
     - Dirt detection may fail under different lighting
     - Ensure consistent conditions
  
  4) Increase spray duration:
     spray.spray_on(duration=2.0)  # Longer spray
  
  5) Verify dirt spots being detected:
     # Add visualization
     cv2.imshow("Dirt Detection", window_region)
"""

"""
PROBLEM: Spray activates but doesn't clean effectively
SYMPTOMS:
  Spray works but dirt remains after attempt

SOLUTIONS:
  1) Check spray hardware:
     - Water level in tank
     - Nozzle not clogged
     - Pump pressure adequate
  
  2) Extend spray duration:
     spray.spray_on(duration=3.0)  # Was 1.5s
  
  3) Activate wiper after spray:
     spray.spray_on(duration=2.0)
     spray.wiper_on(duration=2.0)
  
  4) Multiple spray cycles:
     for _ in range(3):
         spray.spray_on(duration=1.0)
         time.sleep(0.5)
"""


# ============================================================================
# DEBUGGING TOOLS & COMMANDS
# ============================================================================

"""
USEFUL DEBUGGING COMMANDS:

1. Test individual components:
   python quick_start.py 1   # Camera test
   python quick_start.py 2   # Serial test
   python quick_start.py 3   # Window detection
   python quick_start.py 4   # Dirt detection

2. Interactive calibration:
   python calibration.py     # GUI calibration tool

3. Visual debugging:
   system.visualize_detection("output.jpg")

4. Check environment:
   python -c "import cv2; print(cv2.__version__)"
   python -c "import serial; print(serial.__version__)"

5. Monitor ESP32 output:
   # Arduino IDE: Tools > Serial Monitor (115200 baud)

6. Check network:
   ping 192.168.4.1          # Windows
   ping -c 4 192.168.4.1     # Linux/Mac
   
7. Test image capture:
   curl -o frame.jpg http://192.168.4.1/capture

8. Performance analysis:
   # Add timing code
   import time
   t = time.time()
   # ... operation ...
   print(f"Time: {(time.time()-t)*1000:.1f}ms")
"""


# ============================================================================
# QUICK REFERENCE TABLE
# ============================================================================

"""
╔════════════════════════════════════════════════════════════════════════════╗
║                         QUICK REFERENCE TABLE                              ║
╠════════════════════════════════════════════════════════════════════════════╣
║ Issue                              │ First Try                              ║
╟────────────────────────────────────┼────────────────────────────────────────╢
║ Camera not connecting              │ Check WiFi, ping 192.168.4.1          ║
║ Serial port not found              │ Check Device Manager, update config    ║
║ Blurry images                      │ Adjust lens focus ring                 ║
║ Window not detected                │ Check lighting, try YOLO               ║
║ Dirt not detected                  │ Adjust DIRT_THRESHOLD parameter       ║
║ Slow performance                   │ Reduce frame size or use basic detect  ║
║ Spray doesn't activate             │ Check relay wiring and power           ║
║ Cleaning stops unexpectedly        │ Check logs, verify WiFi/Serial stable ║
╚════════════════════════════════════════════════════════════════════════════╝
"""


if __name__ == "__main__":
    print(__doc__)
    print("\nFor detailed solutions, search this file for your specific issue.")
