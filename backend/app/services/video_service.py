"""
Video processing service - Extract frames from video files
"""
import cv2
import numpy as np
from pathlib import Path
from typing import Tuple, Optional
import base64
from io import BytesIO
from PIL import Image


class VideoProcessor:
    """Handle video frame extraction and processing"""
    
    def __init__(self, video_path: str):
        self.video_path = video_path
        self.cap = None
        self._open_video()
        
    def _open_video(self):
        """Open video file"""
        self.cap = cv2.VideoCapture(self.video_path)
        if not self.cap.isOpened():
            raise ValueError(f"Could not open video: {self.video_path}")
    
    def get_video_info(self) -> dict:
        """Get video metadata"""
        if not self.cap:
            self._open_video()
            
        info = {
            "total_frames": int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)),
            "fps": self.cap.get(cv2.CAP_PROP_FPS),
            "width": int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            "height": int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            "duration": int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) / self.cap.get(cv2.CAP_PROP_FPS))
        }
        return info
    
    def extract_frame(self, frame_index: int, channel: Optional[str] = None) -> np.ndarray:
        """
        Extract a single frame from video
        
        Args:
            frame_index: Frame number (0-based)
            channel: Optional channel to extract ('red', 'green', 'blue', or None for RGB)
            
        Returns:
            numpy array of the frame in RGB format
        """
        if not self.cap:
            self._open_video()
            
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
        ret, frame = self.cap.read()
        
        if not ret:
            raise ValueError(f"Could not read frame {frame_index}")
        
        # Convert BGR to RGB
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Fix orientation: flip both vertically and horizontally (180 degree rotation)
        # Note: Must use .copy() to create contiguous array (flips create negative strides)
        frame_rgb = np.flipud(frame_rgb)  # Flip vertically (upside down)
        frame_rgb = np.fliplr(frame_rgb)  # Flip horizontally (left-right)
        frame_rgb = frame_rgb.copy()  # Create contiguous copy for torch compatibility
        
        # Extract specific channel if requested
        if channel:
            channel_map = {'red': 0, 'green': 1, 'blue': 2}
            if channel.lower() in channel_map:
                # Create a 3-channel image with only the specified channel
                single_channel = frame_rgb[:, :, channel_map[channel.lower()]]
                frame_rgb = np.stack([single_channel] * 3, axis=-1)
        
        return frame_rgb
    
    def extract_frame_base64(self, frame_index: int, channel: Optional[str] = None) -> str:
        """
        Extract frame and return as base64 encoded string
        
        Args:
            frame_index: Frame number
            channel: Optional channel to extract
            
        Returns:
            Base64 encoded PNG image string
        """
        frame = self.extract_frame(frame_index, channel)
        
        # Convert to PIL Image
        img = Image.fromarray(frame)
        
        # Save to bytes buffer
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        
        # Encode to base64
        img_base64 = base64.b64encode(buffer.read()).decode('utf-8')
        return f"data:image/png;base64,{img_base64}"
    
    def get_frame_thumbnails(self, num_thumbnails: int = 10) -> list:
        """
        Generate thumbnail previews from video
        
        Args:
            num_thumbnails: Number of thumbnails to generate
            
        Returns:
            List of dicts with frame_index and base64 image
        """
        info = self.get_video_info()
        total_frames = info['total_frames']
        
        # Calculate frame indices for thumbnails
        step = max(1, total_frames // num_thumbnails)
        frame_indices = list(range(0, total_frames, step))[:num_thumbnails]
        
        thumbnails = []
        for idx in frame_indices:
            try:
                img_b64 = self.extract_frame_base64(idx)
                thumbnails.append({
                    'frame_index': idx,
                    'image': img_b64
                })
            except Exception as e:
                print(f"Error extracting thumbnail at frame {idx}: {e}")
                continue
        
        return thumbnails
    
    def release(self):
        """Release video capture"""
        if self.cap:
            self.cap.release()
            self.cap = None
    
    def __del__(self):
        """Cleanup on deletion"""
        self.release()
