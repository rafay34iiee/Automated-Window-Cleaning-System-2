"""
Gradio Web Interface for Automated Window Cleaning System
Provides interactive UI for system control, monitoring, and visualization
"""

import gradio as gr
import cv2
import numpy as np
import threading
import time
from datetime import datetime
from typing import Tuple, Optional
import logging
import importlib.util
import sys
import os

# Load image_processing module with space in name
script_dir = os.path.dirname(os.path.abspath(__file__))
image_processing_path = os.path.join(script_dir, "image processing.py")
spec = importlib.util.spec_from_file_location("image_processing", image_processing_path)
image_processing = importlib.util.module_from_spec(spec)
sys.modules["image_processing"] = image_processing
spec.loader.exec_module(image_processing)

Config = image_processing.Config
WindowCleaningSystem = image_processing.WindowCleaningSystem
ESPCamCapture = image_processing.ESPCamCapture
WindowDetector = image_processing.WindowDetector
DirtDetector = image_processing.DirtDetector
SerialSprayController = image_processing.SerialSprayController

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global system instance
system = None
config = Config()
is_running = False
current_frame = None
detection_results = {}


class GradioWindowCleaner:
    """Wrapper class for Gradio interface"""
    
    def __init__(self, config: Config):
        self.config = config
        self.system = None
        self.camera = ESPCamCapture(config.ESP32_CAM_URL)
        self.window_detector = WindowDetector()
        self.dirt_detector = DirtDetector(config)
        self.is_running = False
        self.current_frame = None
        self.last_update = None
        
    def initialize_system(self) -> str:
        """Initialize the cleaning system"""
        try:
            self.system = WindowCleaningSystem(self.config)
            if self.system.start():
                self.is_running = True
                return "✅ System initialized successfully"
            else:
                return "❌ Failed to initialize system"
        except Exception as e:
            return f"❌ Error: {str(e)}"
    
    def shutdown_system(self) -> str:
        """Shutdown the cleaning system"""
        try:
            if self.system:
                self.system.stop()
                self.is_running = False
            return "✅ System shutdown successfully"
        except Exception as e:
            return f"❌ Error: {str(e)}"
    
    def capture_frame(self) -> Tuple[Optional[np.ndarray], str]:
        """Capture a frame from ESP32-CAM"""
        try:
            frame = self.camera.get_frame()
            if frame is not None:
                self.current_frame = frame
                self.last_update = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                return frame, f"✅ Frame captured at {self.last_update}"
            else:
                return None, "❌ Failed to capture frame"
        except Exception as e:
            return None, f"❌ Error: {str(e)}"
    
    def detect_window_region(self, frame: Optional[np.ndarray] = None) -> Tuple[Optional[np.ndarray], str, dict]:
        """Detect window region in frame"""
        try:
            if frame is None:
                frame = self.current_frame
            
            if frame is None:
                return None, "❌ No frame available", {}
            
            window_coords = self.window_detector.detect_window(frame)
            
            if window_coords is None:
                return frame, "⚠️ No window detected", {}
            
            x, y, w, h = window_coords
            
            # Draw rectangle on frame
            annotated_frame = frame.copy()
            cv2.rectangle(annotated_frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            cv2.putText(annotated_frame, f"Window: ({x},{y}) {w}x{h}", 
                       (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            results = {
                "x": int(x),
                "y": int(y),
                "width": int(w),
                "height": int(h),
                "area": int(w * h)
            }
            
            return annotated_frame, "✅ Window detected", results
            
        except Exception as e:
            return None, f"❌ Error: {str(e)}", {}
    
    def detect_dirt_spots(self, frame: Optional[np.ndarray] = None) -> Tuple[Optional[np.ndarray], str, dict]:
        """Detect dirt spots on window"""
        try:
            if frame is None:
                frame = self.current_frame
            
            if frame is None:
                return None, "❌ No frame available", {}
            
            window_coords = self.window_detector.detect_window(frame)
            if window_coords is None:
                return frame, "⚠️ Window not detected first", {}
            
            x, y, w, h = window_coords
            window_region = frame[y:y+h, x:x+w]
            
            dirt_spots = self.dirt_detector.detect_dirt(window_region)
            
            # Draw dirt spots
            annotated_frame = frame.copy()
            cv2.rectangle(annotated_frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            
            for i, (dx, dy, dw, dh) in enumerate(dirt_spots):
                cx, cy = x + dx, y + dy
                cv2.rectangle(annotated_frame, (cx, cy), (cx+dw, cy+dh), (0, 0, 255), 2)
                cv2.putText(annotated_frame, f"D{i+1}", (cx, cy-5),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
            
            results = {
                "dirt_spots_found": len(dirt_spots),
                "window_area": int(w * h),
                "dirt_percentage": round((sum(dw*dh for _,_,dw,dh in dirt_spots) / (w*h) * 100), 2) if dirt_spots else 0
            }
            
            for i, (dx, dy, dw, dh) in enumerate(dirt_spots):
                results[f"spot_{i+1}"] = f"({dx},{dy}) {dw}x{dh}"
            
            return annotated_frame, f"✅ Found {len(dirt_spots)} dirt spots", results
            
        except Exception as e:
            return None, f"❌ Error: {str(e)}", {}
    
    def test_spray(self, spray_duration: float = 1.5) -> str:
        """Test spray activation"""
        try:
            if not self.is_running or not self.system:
                return "❌ System not initialized"
            
            logger.info(f"Testing spray for {spray_duration} seconds...")
            self.system.spray_controller.spray_on(duration=spray_duration)
            return f"✅ Spray test completed ({spray_duration}s)"
            
        except Exception as e:
            return f"❌ Error: {str(e)}"
    
    def test_wiper(self, wiper_duration: float = 1.0) -> str:
        """Test wiper activation"""
        try:
            if not self.is_running or not self.system:
                return "❌ System not initialized"
            
            logger.info(f"Testing wiper for {wiper_duration} seconds...")
            self.system.spray_controller.wiper_on(duration=wiper_duration)
            return f"✅ Wiper test completed ({wiper_duration}s)"
            
        except Exception as e:
            return f"❌ Error: {str(e)}"
    
    def clean_window(self, max_attempts: int = 3) -> str:
        """Execute full window cleaning cycle"""
        try:
            if not self.is_running or not self.system:
                return "❌ System not initialized"
            
            logger.info(f"Starting window cleaning (max {max_attempts} attempts)...")
            success = self.system.clean_window(max_attempts=max_attempts)
            
            if success:
                return f"✅ Window cleaning completed successfully!"
            else:
                return f"⚠️ Window cleaning completed but may not be fully clean"
                
        except Exception as e:
            return f"❌ Error: {str(e)}"
    
    def update_config(self, cam_url: str, serial_port: str, 
                     dirt_threshold: int, min_dirt_area: int) -> str:
        """Update system configuration"""
        try:
            self.config.ESP32_CAM_URL = cam_url
            self.config.SERIAL_PORT = serial_port
            self.config.DIRT_THRESHOLD = dirt_threshold
            self.config.MIN_DIRT_AREA = min_dirt_area
            
            self.camera = ESPCamCapture(self.config.ESP32_CAM_URL)
            self.dirt_detector = DirtDetector(self.config)
            
            return "✅ Configuration updated successfully"
            
        except Exception as e:
            return f"❌ Error: {str(e)}"
    
    def get_system_status(self) -> str:
        """Get current system status"""
        status_lines = [
            "📊 SYSTEM STATUS",
            "─" * 40,
            f"Status: {'🟢 Running' if self.is_running else '🔴 Stopped'}",
            f"Camera URL: {self.config.ESP32_CAM_URL}",
            f"Serial Port: {self.config.SERIAL_PORT}",
            f"Dirt Threshold: {self.config.DIRT_THRESHOLD}",
            f"Min Dirt Area: {self.config.MIN_DIRT_AREA}",
            f"Last Frame: {self.last_update or 'Never'}",
            "─" * 40,
        ]
        return "\n".join(status_lines)


def create_gradio_interface():
    """Create Gradio web interface"""
    
    cleaner = GradioWindowCleaner(config)
    
    with gr.Blocks(title="Window Cleaning System") as demo:
        
        gr.Markdown("""
        # 🪟 Automated Window Cleaning System
        Control and monitor your ESP32-CAM based window cleaning drone
        """)
        
        # Status Section
        with gr.Row():
            with gr.Column():
                status_output = gr.Textbox(
                    label="System Status",
                    value=cleaner.get_system_status(),
                    lines=8,
                    interactive=False
                )
                status_button = gr.Button("🔄 Refresh Status", scale=1)
        
        # System Control Section
        gr.Markdown("## 🎮 System Control")
        with gr.Row():
            init_btn = gr.Button("✅ Initialize System", variant="primary", scale=1)
            shutdown_btn = gr.Button("❌ Shutdown System", scale=1)
            init_output = gr.Textbox(label="System Output", lines=2)
        
        # Camera & Detection Section
        gr.Markdown("## 📸 Camera & Detection")
        with gr.Row():
            with gr.Column():
                capture_btn = gr.Button("📷 Capture Frame", variant="primary", scale=1)
                capture_output = gr.Textbox(label="Capture Status", lines=1)
                frame_display = gr.Image(label="Current Frame", type="numpy")
            
            with gr.Column():
                detect_window_btn = gr.Button("🔍 Detect Window", scale=1)
                window_output = gr.Textbox(label="Detection Status", lines=1)
                window_results = gr.JSON(label="Window Coordinates", visible=True)
        
        # Dirt Detection Section
        gr.Markdown("## 🔎 Dirt Detection")
        with gr.Row():
            with gr.Column():
                detect_dirt_btn = gr.Button("🚨 Detect Dirt", scale=1)
                dirt_output = gr.Textbox(label="Detection Status", lines=1)
                dirt_results = gr.JSON(label="Dirt Detection Results")
            
            with gr.Column():
                dirt_display = gr.Image(label="Annotated Detection", type="numpy")
        
        # Hardware Control Section
        gr.Markdown("## ⚙️ Hardware Control")
        with gr.Row():
            with gr.Column():
                gr.Markdown("**Spray Control**")
                spray_duration = gr.Slider(
                    minimum=0.5, maximum=5.0, value=1.5, step=0.5,
                    label="Spray Duration (seconds)"
                )
                spray_btn = gr.Button("💦 Test Spray", scale=1)
                spray_output = gr.Textbox(label="Spray Status", lines=1)
            
            with gr.Column():
                gr.Markdown("**Wiper Control**")
                wiper_duration = gr.Slider(
                    minimum=0.5, maximum=5.0, value=1.0, step=0.5,
                    label="Wiper Duration (seconds)"
                )
                wiper_btn = gr.Button("🧹 Test Wiper", scale=1)
                wiper_output = gr.Textbox(label="Wiper Status", lines=1)
        
        # Cleaning Cycle Section
        gr.Markdown("## 🧼 Full Cleaning Cycle")
        with gr.Row():
            with gr.Column():
                max_attempts = gr.Slider(
                    minimum=1, maximum=10, value=3, step=1,
                    label="Maximum Attempts"
                )
                clean_btn = gr.Button("🚀 START CLEANING", variant="primary", scale=2)
                clean_output = gr.Textbox(label="Cleaning Status", lines=2)
        
        # Configuration Section
        gr.Markdown("## ⚙️ Configuration")
        with gr.Row():
            with gr.Column():
                cam_url = gr.Textbox(
                    label="Camera URL",
                    value=config.ESP32_CAM_URL,
                    placeholder="http://192.168.4.1/capture"
                )
                serial_port = gr.Textbox(
                    label="Serial Port",
                    value=config.SERIAL_PORT,
                    placeholder="COM4"
                )
            
            with gr.Column():
                dirt_threshold = gr.Slider(
                    minimum=100, maximum=240, value=config.DIRT_THRESHOLD, step=10,
                    label="Dirt Threshold"
                )
                min_dirt_area = gr.Slider(
                    minimum=10, maximum=200, value=config.MIN_DIRT_AREA, step=10,
                    label="Minimum Dirt Area"
                )
            
            with gr.Column():
                config_btn = gr.Button("💾 Update Config", scale=1)
                config_output = gr.Textbox(label="Config Status", lines=1)
        
        # Help Section
        gr.Markdown("""
        ## 📖 Help & Documentation
        
        **Quick Start:**
        1. Click "Initialize System" to start
        2. Click "Capture Frame" to get a camera feed
        3. Click "Detect Window" to locate the window
        4. Click "Detect Dirt" to find dirty spots
        5. Click "START CLEANING" for full cleaning cycle
        
        **Hardware Requirements:**
        - ESP32-CAM with WiFi
        - Serial connection to spray/wiper controller
        - Pump and wiper motors connected via relays
        """)
        
        # Button Event Handlers
        status_button.click(
            lambda: cleaner.get_system_status(),
            outputs=status_output
        )
        
        init_btn.click(
            lambda: cleaner.initialize_system(),
            outputs=init_output
        )
        
        shutdown_btn.click(
            lambda: cleaner.shutdown_system(),
            outputs=init_output
        )
        
        capture_btn.click(
            lambda: cleaner.capture_frame(),
            outputs=[frame_display, capture_output]
        )
        
        detect_window_btn.click(
            lambda: cleaner.detect_window_region(),
            outputs=[frame_display, window_output, window_results]
        )
        
        detect_dirt_btn.click(
            lambda: cleaner.detect_dirt_spots(),
            outputs=[dirt_display, dirt_output, dirt_results]
        )
        
        spray_btn.click(
            lambda duration: cleaner.test_spray(duration),
            inputs=spray_duration,
            outputs=spray_output
        )
        
        wiper_btn.click(
            lambda duration: cleaner.test_wiper(duration),
            inputs=wiper_duration,
            outputs=wiper_output
        )
        
        clean_btn.click(
            lambda attempts: cleaner.clean_window(int(attempts)),
            inputs=max_attempts,
            outputs=clean_output
        )
        
        config_btn.click(
            lambda url, port, threshold, area: cleaner.update_config(url, port, threshold, area),
            inputs=[cam_url, serial_port, dirt_threshold, min_dirt_area],
            outputs=config_output
        )
    
    return demo


if __name__ == "__main__":
    import sys
    
    # Parse command line arguments
    host = "0.0.0.0"
    port = 7860
    share = False
    
    if len(sys.argv) > 1:
        port = int(sys.argv[1])
    if "--share" in sys.argv:
        share = True
    
    print("\n" + "="*70)
    print("[*] GRADIO WEB INTERFACE - WINDOW CLEANING SYSTEM")
    print("="*70)
    print(f"\n[>] Server starting on http://localhost:{port}")
    print(f"[>] Share link: {share}")
    print("\n[!] Open your browser and navigate to the above URL")
    print("="*70 + "\n")
    
    demo = create_gradio_interface()
    demo.launch(
        server_name=host,
        server_port=port,
        share=share,
        theme=gr.themes.Soft(),
        show_error=True,
        _frontend=False
    )
