"""
Event Manager - Manages event lifecycle from detection to VLM analysis
Implements the timeline logic: t=-5 to t=0 (pre-roll), t=0 to t=+2 (post-roll), t=+X (VLM)
"""

import uuid
import asyncio
from datetime import datetime
from typing import Optional, Callable, List, Dict
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from .ring_buffer import RingBuffer
from .video_recorder import VideoRecorder
from .mock_vlm import MockVLM
from .models import Event, Detection, VLMAnalysis


class EventManager:
    """Manages detection events from creation through VLM analysis"""
    
    def __init__(
        self,
        db_session_factory,
        ring_buffer: RingBuffer,
        video_recorder: VideoRecorder,
        vlm: MockVLM,
        preroll_seconds: float = 5.0,
        postroll_seconds: float = 2.0,
        grace_period_seconds: float = 3.5
    ):
        """
        Initialize event manager
        
        Args:
            db_session_factory: Async session factory for database
            ring_buffer: Ring buffer for frame storage
            video_recorder: Video recorder instance
            vlm: VLM analyzer instance
            preroll_seconds: Pre-roll duration before event trigger
            postroll_seconds: Post-roll duration after event trigger
            grace_period_seconds: Grace period before stopping recording
        """
        self.db_session_factory = db_session_factory
        self.ring_buffer = ring_buffer
        self.video_recorder = video_recorder
        self.vlm = vlm
        self.preroll_seconds = preroll_seconds
        self.postroll_seconds = postroll_seconds
        self.grace_period_seconds = grace_period_seconds
        
        self.active_event = None
        self.event_callbacks = []  # Callbacks for event updates
        
    def add_event_callback(self, callback: Callable):
        """Add a callback to be called when events are created/updated"""
        self.event_callbacks.append(callback)
    
    async def _notify_event_created(self, event_data: dict):
        """Notify all callbacks of new event"""
        for callback in self.event_callbacks:
            try:
                await callback("event_created", event_data)
            except Exception as e:
                print(f"Error in event callback: {e}")
    
    async def _notify_event_updated(self, event_id: str, update_data: dict):
        """Notify all callbacks of event update"""
        for callback in self.event_callbacks:
            try:
                await callback("event_updated", {"event_id": event_id, **update_data})
            except Exception as e:
                print(f"Error in event callback: {e}")
    
    async def on_detection(self, metadata: Dict) -> Optional[str]:
        """
        Handle new detection from mock detector
        
        Args:
            metadata: Detection metadata from detector
            
        Returns:
            Event ID if new event created, None otherwise
        """
        # If there's already an active event, extend it
        if self.active_event:
            await self._extend_event(metadata)
            return None
        
        # Check if this is a significant detection (has detections)
        if metadata.get("num_detections", 0) == 0:
            return None
        
        # Create new event
        event_id = await self._create_event(metadata)
        return event_id
    
    async def _create_event(self, metadata: Dict) -> str:
        """Create a new event and start recording"""
        event_id = f"evt_{uuid.uuid4().hex[:12]}"
        
        print(f"🎬 Creating event {event_id}")
        
        # Start recording first
        recording_info = await self.video_recorder.start_recording(event_id)
        
        # Get pre-roll frames from ring buffer (actual frame arrays)
        preroll_frame_arrays = await self.ring_buffer.get_frames_as_numpy(self.preroll_seconds)
        
        # Add pre-roll frames to recording
        if preroll_frame_arrays:
            await self.video_recorder.add_frames_batch(preroll_frame_arrays)
            print(f"📹 Added {len(preroll_frame_arrays)} pre-roll frames to {event_id}")
        
        # Store active event info
        self.active_event = {
            "event_id": event_id,
            "start_time": datetime.utcnow(),
            "detections": metadata.get("detections", []),
            "last_detection_time": datetime.utcnow(),
            "recording_info": recording_info
        }
        
        # Save to database
        async with self.db_session_factory() as session:
            # Create event record
            event = Event(
                event_id=event_id,
                timestamp=self.active_event["start_time"],
                status="recording",
                camera_id="camera_1"
            )
            session.add(event)
            
            # Add detections
            for det in metadata.get("detections", []):
                detection = Detection(
                    event_id=event_id,
                    track_id=det.get("track_id"),
                    class_id=det["class_id"],
                    class_name=det["class_name"],
                    confidence=det["confidence"],
                    bbox_x1=det["bbox"][0],
                    bbox_y1=det["bbox"][1],
                    bbox_x2=det["bbox"][2],
                    bbox_y2=det["bbox"][3]
                )
                session.add(detection)
            
            await session.commit()
        
        # Notify callbacks
        await self._notify_event_created({
            "event_id": event_id,
            "timestamp": self.active_event["start_time"].isoformat(),
            "status": "recording",
            "detections": metadata.get("detections", [])
        })
        
        # Schedule event finalization
        asyncio.create_task(self._monitor_event())
        
        return event_id
    
    async def _extend_event(self, metadata: Dict):
        """Extend active event with new detections"""
        if not self.active_event:
            return
        
        # Update last detection time
        self.active_event["last_detection_time"] = datetime.utcnow()
        
        # Add new detections
        for det in metadata.get("detections", []):
            if det not in self.active_event["detections"]:
                self.active_event["detections"].append(det)
    
    async def _monitor_event(self):
        """Monitor active event and finalize when appropriate"""
        if not self.active_event:
            return
        
        event_id = self.active_event["event_id"]
        
        # Wait for post-roll period
        await asyncio.sleep(self.postroll_seconds)
        
        # Wait for grace period (checking for new detections)
        grace_start = datetime.utcnow()
        while (datetime.utcnow() - self.active_event["last_detection_time"]).total_seconds() < self.grace_period_seconds:
            await asyncio.sleep(0.5)
        
        # Finalize recording
        await self._finalize_event(event_id)
    
    async def _finalize_event(self, event_id: str):
        """Finalize event recording and trigger VLM analysis"""
        if not self.active_event or self.active_event["event_id"] != event_id:
            return
        
        print(f"📹 Finalizing event {event_id}")
        
        # Finalize recording
        recording_result = await self.video_recorder.finalize_recording()
        
        if not recording_result:
            return
        
        # Update database with clip info
        async with self.db_session_factory() as session:
            result = await session.execute(
                select(Event).where(Event.event_id == event_id)
            )
            event = result.scalar_one_or_none()
            
            if event:
                event.clip_path = recording_result["clip_path"]
                event.thumbnail_path = recording_result["thumbnail_path"]
                event.duration = recording_result["duration"]
                event.status = "analyzing"
                await session.commit()
        
        # Clear active event
        detections = self.active_event["detections"]
        self.active_event = None
        
        # Trigger VLM analysis (async)
        asyncio.create_task(self._analyze_event(event_id, detections))
    
    async def _analyze_event(self, event_id: str, detections: List[Dict]):
        """Perform VLM analysis on event"""
        if not detections:
            return
        
        print(f"🤖 Analyzing event {event_id} with VLM")
        
        # Get the primary detection (highest confidence)
        primary_detection = max(detections, key=lambda d: d.get("confidence", 0))
        detected_class = primary_detection["class_name"]
        
        # Run VLM analysis
        vlm_result = await self.vlm.analyze_async(detected_class, primary_detection.get("confidence", 0.85))
        
        # Save VLM analysis to database
        async with self.db_session_factory() as session:
            result = await session.execute(
                select(Event).where(Event.event_id == event_id)
            )
            event = result.scalar_one_or_none()
            
            if event:
                vlm_analysis = VLMAnalysis(
                    event_id=event_id,
                    is_animal=vlm_result.get("is_animal", True),
                    common_name=vlm_result.get("common_name"),
                    scientific_name=vlm_result.get("scientific_name"),
                    description=vlm_result.get("description"),
                    habitat=vlm_result.get("habitat"),
                    behavior=vlm_result.get("behavior"),
                    safety_info=vlm_result.get("safety_info"),
                    conservation_status=vlm_result.get("conservation_status"),
                    is_dangerous=vlm_result.get("is_dangerous", False)
                )
                session.add(vlm_analysis)
                
                event.status = "completed"
                await session.commit()
        
        print(f"✓ Event {event_id} analysis complete: {vlm_result.get('common_name', detected_class)}")
        
        # Notify callbacks
        await self._notify_event_updated(event_id, {
            "status": "completed",
            "vlm_analysis": vlm_result
        })
    
    async def get_recent_events(self, limit: int = 10) -> List[Dict]:
        """Get recent events from database"""
        async with self.db_session_factory() as session:
            result = await session.execute(
                select(Event)
                .order_by(desc(Event.timestamp))
                .limit(limit)
            )
            events = result.scalars().all()
            
            event_list = []
            for event in events:
                event_dict = {
                    "event_id": event.event_id,
                    "timestamp": event.timestamp.isoformat(),
                    "status": event.status,
                    "clip_path": event.clip_path,
                    "thumbnail_path": event.thumbnail_path,
                    "duration": event.duration,
                    "camera_id": event.camera_id
                }
                event_list.append(event_dict)
            
            return event_list

