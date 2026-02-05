"""
Video Recorder - Records event clips to disk with real video encoding
Handles video encoding, thumbnail generation, and file management
"""

from datetime import datetime
from typing import Optional, List
from pathlib import Path
import numpy as np
import cv2
import logging

from .frame_utils import resize_frame

logger = logging.getLogger(__name__)


class VideoRecorder:
    """Records event clips and generates thumbnails using OpenCV"""
    
    def __init__(self, clips_dir: str = None, fps: float = 30.0, width: int = 640, height: int = 480):
        """
        Initialize video recorder
        
        Args:
            clips_dir: Directory to store video clips
            fps: Frames per second for video encoding
            width: Video frame width
            height: Video frame height
        """
        # Default to clips/ in the webrtc_streaming directory
        if clips_dir is None:
            base_dir = Path(__file__).parent.parent
            clips_dir = base_dir / "clips"
        
        self.clips_dir = Path(clips_dir)
        self.fps = fps
        self.width = width
        self.height = height
        self.current_recording = None
        self.video_writer = None
        self.frames_buffer = []
        
        # Create clips directory if it doesn't exist
        self.clips_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"✓ Video recorder initialized (clips dir: {self.clips_dir}, {width}x{height} @ {fps}fps)")
    
    def get_clip_path(self, event_id: str) -> str:
        """Get the file path for an event clip"""
        return str(self.clips_dir / f"{event_id}.mp4")
    
    def get_thumbnail_path(self, event_id: str) -> str:
        """Get the file path for an event thumbnail"""
        return str(self.clips_dir / f"{event_id}_thumb.jpg")
    
    async def start_recording(self, event_id: str) -> dict:
        """
        Start recording an event clip
        
        Args:
            event_id: Unique event identifier
            
        Returns:
            Recording info dict
        """
        clip_path = self.get_clip_path(event_id)
        thumbnail_path = self.get_thumbnail_path(event_id)
        
        self.current_recording = {
            "event_id": event_id,
            "clip_path": clip_path,
            "thumbnail_path": thumbnail_path,
            "start_time": datetime.utcnow(),
            "frame_count": 0
        }
        
        # Initialize OpenCV VideoWriter
        try:
            # Try H.264 codec first, fall back to mp4v
            for fourcc_str in ['avc1', 'mp4v']:
                try:
                    fourcc = cv2.VideoWriter_fourcc(*fourcc_str)
                    self.video_writer = cv2.VideoWriter(
                        clip_path,
                        fourcc,
                        self.fps,
                        (self.width, self.height)
                    )
                    
                    if self.video_writer.isOpened():
                        logger.info(f"📹 Started recording: {event_id} (codec: {fourcc_str})")
                        break
                    else:
                        self.video_writer.release()
                        self.video_writer = None
                except Exception as e:
                    logger.warning(f"Failed to initialize with {fourcc_str}: {e}")
                    continue
            
            if not self.video_writer or not self.video_writer.isOpened():
                logger.error("Failed to initialize video writer with any codec")
                self.video_writer = None
                
        except Exception as e:
            logger.error(f"Error starting video writer: {e}")
            self.video_writer = None
        
        # Clear frames buffer
        self.frames_buffer = []
        
        return self.current_recording
    
    async def add_frame(self, frame_array: np.ndarray) -> None:
        """
        Add a frame to the current recording
        
        Args:
            frame_array: numpy array in BGR format (from aiortc conversion)
        """
        if not self.current_recording:
            return
        
        try:
            # Ensure frame is correct size
            if frame_array.shape[1] != self.width or frame_array.shape[0] != self.height:
                frame_array = cv2.resize(frame_array, (self.width, self.height))
            
            # Write to video
            if self.video_writer and self.video_writer.isOpened():
                self.video_writer.write(frame_array)
            
            # Store first few frames for thumbnail
            if self.current_recording["frame_count"] < 10:
                self.frames_buffer.append(frame_array.copy())
            
            self.current_recording["frame_count"] += 1
            
        except Exception as e:
            logger.error(f"Error adding frame to recording: {e}")
    
    async def add_frames_batch(self, frames: List[np.ndarray]) -> None:
        """
        Add multiple frames at once (for pre-roll)
        
        Args:
            frames: List of numpy arrays
        """
        for frame in frames:
            await self.add_frame(frame)
    
    async def finalize_recording(self) -> Optional[dict]:
        """
        Finalize and save the current recording
        
        Returns:
            Recording info with duration, or None if no recording active
        """
        if not self.current_recording:
            return None
        
        # Calculate duration
        duration = (datetime.utcnow() - self.current_recording["start_time"]).total_seconds()
        
        # Release video writer
        if self.video_writer:
            self.video_writer.release()
            self.video_writer = None
            logger.info(f"✅ Finalized recording: {self.current_recording['event_id']} "
                       f"({duration:.1f}s, {self.current_recording['frame_count']} frames)")
        
        # Generate thumbnail
        if self.frames_buffer:
            await self._generate_thumbnail(
                self.frames_buffer,
                self.current_recording["thumbnail_path"]
            )
        else:
            # No frames - create placeholder
            await self._create_placeholder_thumbnail(
                self.current_recording["thumbnail_path"]
            )
        
        result = {
            **self.current_recording,
            "duration": duration
        }
        
        # Clear state
        self.current_recording = None
        self.frames_buffer = []
        
        return result
    
    async def _generate_thumbnail(self, frames: List[np.ndarray], thumbnail_path: str) -> None:
        """
        Generate thumbnail from recorded frames
        
        Args:
            frames: List of frame arrays
            thumbnail_path: Path to save thumbnail
        """
        try:
            # Use middle frame if available, otherwise first frame
            frame_idx = len(frames) // 2 if len(frames) > 1 else 0
            frame = frames[frame_idx]
            
            # Resize to thumbnail size
            thumbnail = resize_frame(frame, 320, 240, maintain_aspect=True)
            
            # Save as JPEG
            success = cv2.imwrite(thumbnail_path, thumbnail, 
                                 [cv2.IMWRITE_JPEG_QUALITY, 85])
            
            if success:
                logger.info(f"📸 Thumbnail created: {Path(thumbnail_path).name}")
            else:
                logger.error("Failed to write thumbnail")
                await self._create_placeholder_thumbnail(thumbnail_path)
                
        except Exception as e:
            logger.error(f"Error creating thumbnail: {e}")
            await self._create_placeholder_thumbnail(thumbnail_path)
    
    async def _create_placeholder_thumbnail(self, thumbnail_path: str) -> None:
        """Create a placeholder thumbnail"""
        try:
            # Create a simple placeholder image
            placeholder = np.zeros((240, 320, 3), dtype=np.uint8)
            
            # Add text
            cv2.putText(placeholder, "No Preview", (80, 120), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (128, 128, 128), 2)
            
            cv2.imwrite(thumbnail_path, placeholder, [cv2.IMWRITE_JPEG_QUALITY, 85])
            logger.info(f"📸 Placeholder thumbnail created: {Path(thumbnail_path).name}")
            
        except Exception as e:
            logger.error(f"Error creating placeholder thumbnail: {e}")
            # Just touch the file as last resort
            Path(thumbnail_path).touch()
    
    def clip_exists(self, event_id: str) -> bool:
        """Check if a clip file exists for an event"""
        clip_path = Path(self.get_clip_path(event_id))
        return clip_path.exists() and clip_path.stat().st_size > 0
    
    def thumbnail_exists(self, event_id: str) -> bool:
        """Check if a thumbnail exists for an event"""
        thumb_path = Path(self.get_thumbnail_path(event_id))
        return thumb_path.exists() and thumb_path.stat().st_size > 0
    
    async def delete_clip(self, event_id: str) -> bool:
        """
        Delete clip and thumbnail for an event
        
        Args:
            event_id: Event identifier
            
        Returns:
            True if deleted, False if not found
        """
        clip_path = Path(self.get_clip_path(event_id))
        thumb_path = Path(self.get_thumbnail_path(event_id))
        
        deleted = False
        
        if clip_path.exists():
            clip_path.unlink()
            deleted = True
            logger.info(f"Deleted clip: {clip_path.name}")
        
        if thumb_path.exists():
            thumb_path.unlink()
            deleted = True
            logger.info(f"Deleted thumbnail: {thumb_path.name}")
        
        return deleted
