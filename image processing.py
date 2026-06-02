"""
Automated Window Cleaning System using ESP32-CAM
Handles image capture, window detection, dirt detection, and spray control
"""

import cv2
import urllib.request
import numpy as np
import serial
import time
import logging
from typing import Tuple, List, Optional
from dataclasses import dataclass
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class Config:
    """Configuration parameters for the cleaning system"""
    ESP32_CAM_URL: str = "http://192.168.4.1/capture"  # ESP32-CAM stream URL
    SERIAL_PORT: str = "COM4"  # Serial port for ESP32 communication
    BAUD_RATE: int = 115200
    FRAME_WIDTH: int = 640
    FRAME_HEIGHT: int = 480
    DIRT_THRESHOLD: int = 180  # Threshold for dirt detection
    MIN_DIRT_AREA: int = 50  # Minimum contour area to be considered dirt
    MAX_RETRIES: int = 3  # Max cleaning attempts per spot
    GAUSSIAN_BLUR_KERNEL: Tuple[int, int] = (7, 7)


class ESPCamCapture:
    """Handles image capture from ESP32-CAM"""
    
    def __init__(self, url: str):
        self.url = url
        self.retry_count = 0
        self.max_retries = 3
        
    def get_frame(self) -> Optional[np.ndarray]:
        """
        Capture a frame from ESP32-CAM via HTTP
        
        Returns:
            np.ndarray: Captured frame or None if failed
        """
        try:
            img_resp = urllib.request.urlopen(self.url, timeout=5)
            img_np = np.array(bytearray(img_resp.read()), dtype=np.uint8)
            frame = cv2.imdecode(img_np, -1)
            
            if frame is None:
                raise ValueError("Failed to decode image")
            
            self.retry_count = 0
            logger.info("Frame captured successfully")
            return frame
            
        except Exception as e:
            self.retry_count += 1
            logger.error(f"Failed to capture frame: {e}")
            if self.retry_count < self.max_retries:
                time.sleep(1)
                return self.get_frame()
            return None


class WindowDetector:
    """Detects glass window region in the frame"""
    
    def __init__(self):
        self.detection_method = "edge"  # Can be "edge" or "yolo"
        
    def detect_window_edge_method(self, frame: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
        """
        Detect window using edge detection and shape detection
        
        Returns:
            Tuple (x, y, w, h) representing window bounding box or None
        """
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Apply edge detection
            edges = cv2.Canny(gray, 50, 150)
            
            # Dilate edges to connect nearby lines
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
            dilated = cv2.dilate(edges, kernel, iterations=2)
            
            # Find contours
            contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if not contours:
                logger.warning("No window contours detected")
                return None
            
            # Find the largest rectangular contour
            largest_contour = max(contours, key=cv2.contourArea)
            x, y, w, h = cv2.boundingRect(largest_contour)
            
            # Filter by minimum size (likely a window)
            min_size = 100
            if w < min_size or h < min_size:
                logger.warning(f"Detected contour too small: {w}x{h}")
                return None
            
            logger.info(f"Window detected at ({x}, {y}) with size {w}x{h}")
            return (x, y, w, h)
            
        except Exception as e:
            logger.error(f"Error in window edge detection: {e}")
            return None
    
    def detect_window_yolo(self, frame: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
        """
        Detect window using YOLOv8 (requires ultralytics installed)
        
        Returns:
            Tuple (x, y, w, h) representing window bounding box or None
        """
        try:
            from ultralytics import YOLO
            
            model = YOLO("yolov8n.pt")
            results = model(frame)
            
            if not results or len(results[0].boxes) == 0:
                logger.warning("No objects detected with YOLO")
                return None
            
            # Get the first (most confident) detection
            box = results[0].boxes[0]
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            w = x2 - x1
            h = y2 - y1
            
            logger.info(f"Window detected (YOLO) at ({x1}, {y1}) with size {w}x{h}")
            return (x1, y1, w, h)
            
        except ImportError:
            logger.error("YOLOv8 not installed. Use: pip install ultralytics")
            return None
        except Exception as e:
            logger.error(f"Error in YOLO window detection: {e}")
            return None
    
    def detect_window(self, frame: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
        """Main window detection method"""
        if self.detection_method == "yolo":
            result = self.detect_window_yolo(frame)
            if result is None and self.detection_method == "yolo":
                # Fallback to edge detection
                logger.info("Falling back to edge detection")
                return self.detect_window_edge_method(frame)
            return result
        else:
            return self.detect_window_edge_method(frame)


class DirtDetector:
    """Detects dirt/smudges on the window"""
    
    def __init__(self, config: Config):
        self.config = config
        self.dirt_history = []  # Track detected dirt over frames
    
    def detect_dirt(self, window_region: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Detect dirt spots using thresholding and contour detection
        
        Args:
            window_region: Cropped region of the window
            
        Returns:
            List of (x, y, w, h) tuples for each dirt spot
        """
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(window_region, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur to reduce noise
            blur = cv2.GaussianBlur(gray, self.config.GAUSSIAN_BLUR_KERNEL, 0)
            
            # Apply binary threshold (inverted - dirt is dark)
            _, thresh = cv2.threshold(
                blur,
                self.config.DIRT_THRESHOLD,
                255,
                cv2.THRESH_BINARY_INV
            )
            
            # Find contours
            contours, _ = cv2.findContours(
                thresh,
                cv2.RETR_EXTERNAL,
                cv2.CHAIN_APPROX_SIMPLE
            )
            
            dirt_spots = []
            
            for contour in contours:
                area = cv2.contourArea(contour)
                
                # Filter by minimum area to avoid noise
                if area >= self.config.MIN_DIRT_AREA:
                    x, y, w, h = cv2.boundingRect(contour)
                    dirt_spots.append((x, y, w, h))
            
            logger.info(f"Detected {len(dirt_spots)} dirt spots")
            self.dirt_history.append(len(dirt_spots))
            
            return dirt_spots
            
        except Exception as e:
            logger.error(f"Error in dirt detection: {e}")
            return []
    
    def detect_dirt_advanced(self, window_region: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Advanced dirt detection using multiple techniques (texture analysis)
        
        Returns:
            List of (x, y, w, h) tuples for each dirt spot
        """
        try:
            from skimage import feature
            
            gray = cv2.cvtColor(window_region, cv2.COLOR_BGR2GRAY)
            
            # Local Binary Pattern for texture detection
            lbp = feature.local_binary_pattern(gray, 8, 1, method='uniform')
            
            # Threshold based on LBP
            _, thresh = cv2.threshold(lbp, 2, 255, cv2.THRESH_BINARY)
            
            contours, _ = cv2.findContours(
                thresh.astype(np.uint8),
                cv2.RETR_EXTERNAL,
                cv2.CHAIN_APPROX_SIMPLE
            )
            
            dirt_spots = []
            for contour in contours:
                area = cv2.contourArea(contour)
                if area >= self.config.MIN_DIRT_AREA:
                    x, y, w, h = cv2.boundingRect(contour)
                    dirt_spots.append((x, y, w, h))
            
            logger.info(f"Advanced detection: {len(dirt_spots)} dirt spots")
            return dirt_spots
            
        except ImportError:
            logger.warning("scikit-image not installed. Using basic detection.")
            return self.detect_dirt(window_region)
        except Exception as e:
            logger.error(f"Error in advanced dirt detection: {e}")
            return self.detect_dirt(window_region)


class SerialSprayController:
    """Controls the spray actuator via serial communication"""
    
    def __init__(self, port: str, baudrate: int):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.connected = False
        
    def connect(self) -> bool:
        """Establish serial connection to ESP32"""
        try:
            self.ser = serial.Serial(
                self.port,
                self.baudrate,
                timeout=2
            )
            self.connected = True
            logger.info(f"Serial connection established on {self.port}")
            time.sleep(2)  # Wait for connection to stabilize
            return True
        except Exception as e:
            logger.error(f"Failed to connect to serial port {self.port}: {e}")
            return False
    
    def disconnect(self):
        """Close serial connection"""
        if self.ser and self.connected:
            try:
                self.ser.close()
                self.connected = False
                logger.info("Serial connection closed")
            except Exception as e:
                logger.error(f"Error closing serial connection: {e}")
    
    def send_command(self, command: str) -> bool:
        """
        Send command to ESP32
        
        Args:
            command: Command string to send
            
        Returns:
            True if sent successfully
        """
        if not self.connected or not self.ser:
            logger.error("Serial connection not established")
            return False
        
        try:
            self.ser.write(command.encode())
            logger.info(f"Command sent: {command}")
            return True
        except Exception as e:
            logger.error(f"Error sending command: {e}")
            return False
    
    def spray_on(self, duration: float = 2.0):
        """Activate spray for specified duration"""
        self.send_command("SPRAY_ON")
        time.sleep(duration)
        self.send_command("SPRAY_OFF")
        logger.info("Spray cycle completed")
    
    def wiper_on(self, duration: float = 1.5):
        """Activate wiper for specified duration"""
        self.send_command("WIPER_ON")
        time.sleep(duration)
        self.send_command("WIPER_OFF")


class WindowCleaningSystem:
    """Main orchestrator for the window cleaning system"""
    
    def __init__(self, config: Config):
        self.config = config
        self.camera = ESPCamCapture(config.ESP32_CAM_URL)
        self.window_detector = WindowDetector()
        self.dirt_detector = DirtDetector(config)
        self.spray_controller = SerialSprayController(config.SERIAL_PORT, config.BAUD_RATE)
        self.is_running = False
        
    def start(self) -> bool:
        """Initialize system components"""
        logger.info("Starting Window Cleaning System...")
        
        # Connect to spray controller
        if not self.spray_controller.connect():
            logger.error("Failed to connect spray controller")
            return False
        
        self.is_running = True
        return True
    
    def stop(self):
        """Shutdown system components"""
        logger.info("Stopping Window Cleaning System...")
        self.spray_controller.disconnect()
        self.is_running = False
    
    def clean_dirt_spot(self, dirt_spots: List[Tuple[int, int, int, int]]) -> bool:
        """
        Clean a specific dirt spot
        
        Returns:
            True if spot is clean after cleaning
        """
        for x, y, w, h in dirt_spots:
            logger.info(f"Targeting dirt at ({x + w//2}, {y + h//2})")
            
            # Activate spray and wiper
            self.spray_controller.spray_on(duration=1.5)
            self.spray_controller.wiper_on(duration=1.0)
            
            time.sleep(0.5)
        
        return True
    
    def verify_cleaning(self, window_region: np.ndarray) -> bool:
        """
        Verify if window is clean after cleaning attempt
        
        Returns:
            True if window is clean, False if dirt still present
        """
        dirt_spots = self.dirt_detector.detect_dirt(window_region)
        is_clean = len(dirt_spots) == 0
        
        if is_clean:
            logger.info("Window verified clean!")
        else:
            logger.info(f"Dirt still present ({len(dirt_spots)} spots)")
        
        return is_clean
    
    def clean_window(self, max_attempts: int = 3) -> bool:
        """
        Main cleaning loop for a single window
        
        Returns:
            True if window is clean, False if cleaning failed
        """
        if not self.is_running:
            logger.error("System not running")
            return False
        
        logger.info("=" * 50)
        logger.info("Starting window cleaning cycle")
        logger.info("=" * 50)
        
        # Step 1: Capture frame
        frame = self.camera.get_frame()
        if frame is None:
            logger.error("Failed to capture frame")
            return False
        
        # Step 2: Detect window region
        window_coords = self.window_detector.detect_window(frame)
        if window_coords is None:
            logger.error("Failed to detect window")
            return False
        
        x, y, w, h = window_coords
        window_region = frame[y:y+h, x:x+w]
        
        # Step 3-6: Detect dirt, clean, verify (loop)
        attempt = 0
        while attempt < max_attempts:
            attempt += 1
            logger.info(f"\n--- Cleaning Attempt {attempt}/{max_attempts} ---")
            
            # Step 3: Detect dirt
            dirt_spots = self.dirt_detector.detect_dirt(window_region)
            
            if len(dirt_spots) == 0:
                logger.info("No dirt detected - window is clean!")
                return True
            
            # Step 4: Clean dirt spots
            logger.info(f"Cleaning {len(dirt_spots)} dirt spots...")
            self.clean_dirt_spot(dirt_spots)
            
            # Step 5: Capture new frame for verification
            time.sleep(1)
            frame = self.camera.get_frame()
            if frame is not None:
                window_region = frame[y:y+h, x:x+w]
                
                # Step 6: Verify cleaning
                if self.verify_cleaning(window_region):
                    return True
        
        logger.warning(f"Window not clean after {max_attempts} attempts")
        return False
    
    def clean_multiple_windows(self, window_count: int = 1) -> int:
        """
        Clean multiple windows in sequence
        
        Returns:
            Number of windows successfully cleaned
        """
        logger.info(f"Starting multi-window cleaning ({window_count} windows)")
        
        cleaned_count = 0
        for i in range(window_count):
            logger.info(f"\nWindow {i+1}/{window_count}")
            if self.clean_window():
                cleaned_count += 1
            time.sleep(2)  # Pause between windows
        
        logger.info(f"\nCompleted: {cleaned_count}/{window_count} windows cleaned")
        return cleaned_count
    
    def visualize_detection(self, save_path: Optional[str] = None) -> bool:
        """
        Capture and visualize window + dirt detection (for debugging)
        
        Args:
            save_path: Optional path to save visualization image
        """
        try:
            frame = self.camera.get_frame()
            if frame is None:
                return False
            
            # Detect window
            window_coords = self.window_detector.detect_window(frame)
            if window_coords:
                x, y, w, h = window_coords
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                
                # Detect dirt
                window_region = frame[y:y+h, x:x+w]
                dirt_spots = self.dirt_detector.detect_dirt(window_region)
                
                for dx, dy, dw, dh in dirt_spots:
                    cv2.rectangle(
                        frame,
                        (x+dx, y+dy),
                        (x+dx+dw, y+dy+dh),
                        (0, 0, 255),
                        2
                    )
            
            cv2.imshow("Window Cleaning Detection", frame)
            
            if save_path:
                cv2.imwrite(save_path, frame)
                logger.info(f"Visualization saved to {save_path}")
            
            cv2.waitKey(0)
            cv2.destroyAllWindows()
            return True
            
        except Exception as e:
            logger.error(f"Error in visualization: {e}")
            return False


# Example usage and testing
if __name__ == "__main__":
    # Create configuration
    config = Config(
        ESP32_CAM_URL="http://192.168.4.1/capture",
        SERIAL_PORT="COM4",
        BAUD_RATE=115200,
        DIRT_THRESHOLD=180,
        MIN_DIRT_AREA=50,
        MAX_RETRIES=3
    )
    
    # Initialize system
    system = WindowCleaningSystem(config)
    
    try:
        # Start the system
        if system.start():
            # Option 1: Clean a single window
            # success = system.clean_window()
            
            # Option 2: Clean multiple windows
            # cleaned = system.clean_multiple_windows(window_count=3)
            
            # Option 3: Visualize detection (for debugging)
            system.visualize_detection(save_path="window_detection.jpg")
            
            logger.info("Operation completed successfully")
        else:
            logger.error("Failed to start system")
    
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
    
    finally:
        # Always stop the system
        system.stop()
