"""
Configuration and constants for Window Cleaning System
"""

# ESP32-CAM Configuration
ESP32_CAM_IP = "192.168.100.7"
ESP32_CAM_URL = f"http://{ESP32_CAM_IP}/capture"

# Serial Communication
SERIAL_PORT = "COM6"  # Change based on your system
BAUD_RATE = 115200

# ESP32 Commands (must match firmware)
COMMANDS = {
    "SPRAY_ON": b"SPRAY_ON\n",
    "SPRAY_OFF": b"SPRAY_OFF\n",
    "WIPER_ON": b"WIPER_ON\n",
    "WIPER_OFF": b"WIPER_OFF\n",
    "STATUS": b"STATUS\n",
}

# Image Processing Parameters
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
DIRT_THRESHOLD = 180  # Threshold for dirt detection (0-255)
MIN_DIRT_AREA = 200  # Minimum pixel area to be considered dirt (increased to ignore dust)
GAUSSIAN_BLUR_KERNEL = (7, 7)

# Cleaning Parameters
MAX_CLEANING_ATTEMPTS = 3
SPRAY_DURATION = 1.5  # seconds
WIPER_DURATION = 1.0  # seconds
FRAME_CAPTURE_DELAY = 0.5  # seconds between captures

# Detection Methods
WINDOW_DETECTION_METHOD = "edge"  # "edge" or "yolo"
DIRT_DETECTION_METHOD = "basic"  # "basic" or "advanced"

# Logging
LOG_LEVEL = "INFO"
LOG_FILE = "window_cleaning.log"

# Optional: YOLO Model Configuration
YOLO_MODEL = "yolov8n.pt"  # nano model for speed, can use "yolov8s.pt", "yolov8m.pt"
YOLO_CONFIDENCE = 0.5

# File paths for saved outputs
OUTPUT_DIR = "output"
SAVE_DETECTIONS = True
SAVE_CLEANED_IMAGES = True
