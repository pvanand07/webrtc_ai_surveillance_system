"""
Frame Conversion Utilities
Handles conversion between aiortc VideoFrame and numpy arrays
"""

import numpy as np
from av import VideoFrame
from typing import Tuple
import cv2


def aiortc_frame_to_numpy(frame: VideoFrame) -> np.ndarray:
    """
    Convert aiortc VideoFrame to numpy array in BGR format
    
    Args:
        frame: aiortc VideoFrame
        
    Returns:
        numpy array in BGR format (OpenCV compatible)
    """
    try:
        # Convert to numpy array
        img = frame.to_ndarray(format="bgr24")
        return img
    except Exception as e:
        print(f"Error converting frame to numpy: {e}")
        # Return black frame as fallback
        return np.zeros((480, 640, 3), dtype=np.uint8)


def numpy_to_jpeg(frame: np.ndarray, quality: int = 85) -> bytes:
    """
    Convert numpy array to JPEG bytes
    
    Args:
        frame: numpy array in BGR format
        quality: JPEG quality (0-100)
        
    Returns:
        JPEG encoded bytes
    """
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
    result, encoded_img = cv2.imencode('.jpg', frame, encode_param)
    
    if result:
        return encoded_img.tobytes()
    else:
        raise ValueError("Failed to encode frame as JPEG")


def resize_frame(frame: np.ndarray, width: int, height: int, maintain_aspect: bool = True) -> np.ndarray:
    """
    Resize frame with optional aspect ratio preservation
    
    Args:
        frame: numpy array in BGR format
        width: Target width
        height: Target height
        maintain_aspect: Whether to maintain aspect ratio
        
    Returns:
        Resized numpy array
    """
    if maintain_aspect:
        # Calculate aspect ratio
        h, w = frame.shape[:2]
        aspect = w / h
        target_aspect = width / height
        
        if aspect > target_aspect:
            # Width is limiting factor
            new_w = width
            new_h = int(width / aspect)
        else:
            # Height is limiting factor
            new_h = height
            new_w = int(height * aspect)
        
        # Resize
        resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
        
        # Create canvas and center image
        canvas = np.zeros((height, width, 3), dtype=np.uint8)
        y_offset = (height - new_h) // 2
        x_offset = (width - new_w) // 2
        canvas[y_offset:y_offset+new_h, x_offset:x_offset+new_w] = resized
        
        return canvas
    else:
        return cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)


def create_placeholder_frame(width: int, height: int, text: str = "No Video") -> np.ndarray:
    """
    Create a placeholder frame with text
    
    Args:
        width: Frame width
        height: Frame height
        text: Text to display
        
    Returns:
        numpy array with placeholder
    """
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    
    # Add text
    font = cv2.FONT_HERSHEY_SIMPLEX
    text_size = cv2.getTextSize(text, font, 1, 2)[0]
    text_x = (width - text_size[0]) // 2
    text_y = (height + text_size[1]) // 2
    
    cv2.putText(frame, text, (text_x, text_y), font, 1, (128, 128, 128), 2)
    
    return frame


def validate_frame(frame: np.ndarray, expected_shape: Tuple[int, int] = None) -> bool:
    """
    Validate that frame is properly formatted
    
    Args:
        frame: numpy array to validate
        expected_shape: Optional (height, width) tuple
        
    Returns:
        True if valid, False otherwise
    """
    if frame is None or not isinstance(frame, np.ndarray):
        return False
    
    if len(frame.shape) != 3 or frame.shape[2] != 3:
        return False
    
    if expected_shape:
        if frame.shape[0] != expected_shape[0] or frame.shape[1] != expected_shape[1]:
            return False
    
    return True

