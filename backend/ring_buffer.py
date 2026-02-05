"""
Ring Buffer - Circular buffer for storing recent frames
Maintains last N seconds of frames for pre-roll event recording
"""

from collections import deque
from typing import Optional, List, Dict
from datetime import datetime
import asyncio
import numpy as np


class FrameData:
    """Container for frame data and metadata"""
    def __init__(self, frame_number: int, timestamp: datetime, frame_array: Optional[np.ndarray] = None, metadata: Dict = None):
        self.frame_number = frame_number
        self.timestamp = timestamp
        self.frame_array = frame_array  # Actual frame data
        self.metadata = metadata or {}


class RingBuffer:
    """Circular buffer for storing recent frames"""
    
    def __init__(self, duration_seconds: float = 5.0, fps: float = 30.0):
        """
        Initialize ring buffer
        
        Args:
            duration_seconds: How many seconds of frames to keep
            fps: Frames per second (for calculating buffer size)
        """
        self.duration_seconds = duration_seconds
        self.fps = fps
        self.max_frames = int(duration_seconds * fps)
        self.buffer = deque(maxlen=self.max_frames)
        self.frame_count = 0
        self.lock = asyncio.Lock()
    
    async def add_frame(self, metadata: Dict, frame_array: Optional[np.ndarray] = None) -> None:
        """
        Add a frame to the buffer
        
        Args:
            metadata: Frame metadata (detections, etc.)
            frame_array: Optional numpy array of the actual frame
        """
        async with self.lock:
            frame_data = FrameData(
                frame_number=self.frame_count,
                timestamp=datetime.utcnow(),
                frame_array=frame_array,
                metadata=metadata
            )
            self.buffer.append(frame_data)
            self.frame_count += 1
    
    async def get_frames_as_numpy(self, seconds: float = None) -> List[np.ndarray]:
        """
        Get frame arrays from the last N seconds
        
        Args:
            seconds: Number of seconds to retrieve (default: all buffered frames)
            
        Returns:
            List of numpy arrays (only frames that have frame_array data)
        """
        frames = await self.get_preroll_frames(seconds)
        return [f.frame_array for f in frames if f.frame_array is not None]
    
    async def get_preroll_frames(self, seconds: float = None) -> List[FrameData]:
        """
        Get frames from the last N seconds
        
        Args:
            seconds: Number of seconds to retrieve (default: all buffered frames)
            
        Returns:
            List of FrameData objects
        """
        async with self.lock:
            if not self.buffer:
                return []
            
            if seconds is None:
                return list(self.buffer)
            
            # Calculate how many frames to return
            num_frames = min(int(seconds * self.fps), len(self.buffer))
            
            # Return the most recent N frames
            return list(self.buffer)[-num_frames:] if num_frames > 0 else []
    
    async def get_recent_detections(self, seconds: float = 5.0) -> List[Dict]:
        """
        Get all detections from recent frames
        
        Args:
            seconds: Number of seconds to look back
            
        Returns:
            List of detection metadata
        """
        frames = await self.get_preroll_frames(seconds)
        detections = []
        
        for frame in frames:
            if frame.metadata.get('detections'):
                detections.extend(frame.metadata['detections'])
        
        return detections
    
    def clear(self) -> None:
        """Clear all frames from buffer"""
        self.buffer.clear()
        self.frame_count = 0
    
    def __len__(self) -> int:
        """Return current number of frames in buffer"""
        return len(self.buffer)
    
    @property
    def is_full(self) -> bool:
        """Check if buffer has reached capacity"""
        return len(self.buffer) >= self.max_frames

