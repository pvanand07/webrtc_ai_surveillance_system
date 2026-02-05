"""
Frame Capture Service
Captures frames from MediaRelay and distributes to multiple consumers
"""

import asyncio
import numpy as np
from typing import Callable, List, Optional
from aiortc.contrib.media import MediaRelay
from av import VideoFrame
import logging

from .frame_utils import aiortc_frame_to_numpy

logger = logging.getLogger(__name__)


class FrameCapture:
    """Captures frames from MediaRelay and distributes to consumers"""
    
    def __init__(self, relay: MediaRelay, webcam_player):
        """
        Initialize frame capture service
        
        Args:
            relay: MediaRelay instance
            webcam_player: MediaPlayer instance for webcam
        """
        self.relay = relay
        self.webcam_player = webcam_player
        self.consumers = []
        self.is_running = False
        self.capture_task = None
        self.video_track = None
        
    def add_consumer(self, callback: Callable):
        """
        Add a consumer callback to receive frames
        
        Args:
            callback: Async function that takes (frame_array: np.ndarray, timestamp: float)
        """
        self.consumers.append(callback)
        logger.info(f"Added frame consumer. Total consumers: {len(self.consumers)}")
    
    def remove_consumer(self, callback: Callable):
        """Remove a consumer callback"""
        if callback in self.consumers:
            self.consumers.remove(callback)
            logger.info(f"Removed frame consumer. Total consumers: {len(self.consumers)}")
    
    async def start_capture(self):
        """Start capturing frames from relay"""
        if self.is_running:
            logger.warning("Frame capture already running")
            return
        
        if not self.webcam_player or not self.webcam_player.video:
            logger.error("No webcam video track available")
            return
        
        # Subscribe to relay to get frames
        self.video_track = self.relay.subscribe(self.webcam_player.video)
        
        self.is_running = True
        self.capture_task = asyncio.create_task(self._capture_loop())
        logger.info("✓ Frame capture started")
    
    async def stop_capture(self):
        """Stop capturing frames"""
        self.is_running = False
        
        if self.capture_task:
            self.capture_task.cancel()
            try:
                await self.capture_task
            except asyncio.CancelledError:
                pass
            self.capture_task = None
        
        logger.info("Frame capture stopped")
    
    async def _capture_loop(self):
        """Main capture loop - reads frames and distributes to consumers"""
        frame_count = 0
        
        try:
            while self.is_running:
                try:
                    # Receive frame from track
                    frame = await self.video_track.recv()
                    
                    if frame:
                        frame_count += 1
                        
                        # Convert to numpy array
                        frame_array = aiortc_frame_to_numpy(frame)
                        
                        # Get timestamp
                        timestamp = frame.pts if hasattr(frame, 'pts') else asyncio.get_event_loop().time()
                        
                        # Distribute to all consumers
                        for consumer in self.consumers:
                            try:
                                await consumer(frame_array, timestamp)
                            except Exception as e:
                                logger.error(f"Error in frame consumer: {e}")
                    
                    # Small delay to prevent overwhelming consumers
                    await asyncio.sleep(0.001)
                    
                except Exception as e:
                    if self.is_running:  # Only log if we're not shutting down
                        logger.error(f"Error receiving frame: {e}")
                        await asyncio.sleep(0.1)  # Back off on error
                        
        except asyncio.CancelledError:
            logger.info("Frame capture loop cancelled")
        except Exception as e:
            logger.error(f"Fatal error in capture loop: {e}")
        finally:
            logger.info(f"Frame capture stopped after {frame_count} frames")
    
    @property
    def consumer_count(self) -> int:
        """Get number of active consumers"""
        return len(self.consumers)

