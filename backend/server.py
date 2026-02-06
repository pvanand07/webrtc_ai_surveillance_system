"""
Enhanced FastAPI Server - Surveillance System with WebRTC + AI
Integrates WebRTC streaming, mock YOLO detection, VLM analysis, and real-time updates
"""

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from typing import Set, List
from datetime import datetime, timedelta

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, HTMLResponse, FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from aiortc import RTCPeerConnection, RTCSessionDescription
from aiortc.contrib.media import MediaPlayer, MediaRelay
from sqlalchemy import select, func, desc
from sqlalchemy.orm import selectinload

# Import backend modules
from .database import init_db, AsyncSessionLocal
from .models import Event, Detection, VLMAnalysis, EventSchema, DetectionSchema, WildlifeSchema, StatsSchema
from .mock_detector import MockDetector
from .mock_vlm import MockVLM
from .ring_buffer import RingBuffer
from .video_recorder import VideoRecorder
from .event_manager import EventManager
from .frame_capture import FrameCapture

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global state
pcs: Set[RTCPeerConnection] = set()
relay = None
webcam = None
mock_detector = None
event_manager = None
ring_buffer = None
video_recorder = None
vlm_analyzer = None
frame_capture = None

# WebSocket connections
detection_websockets: Set[WebSocket] = set()
event_websockets: Set[WebSocket] = set()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - startup and shutdown"""
    global relay, webcam, mock_detector, event_manager, ring_buffer, video_recorder, vlm_analyzer, frame_capture
    
    # Startup
    try:
        logger.info("🚀 Starting AI Surveillance System...")
        
        # Initialize database
        await init_db()
        
        # Initialize webcam relay for WebRTC (using existing webcam code)
        relay = MediaRelay()
        
        # Try to initialize webcam (optional, fallback to video file if not available)
        try:
            import platform
            from pathlib import Path
            
            system = platform.system()
            webcam_initialized = False
            
            # Try to initialize webcam
            try:
                if system == "Windows":
                    webcam = MediaPlayer("video=Integrated Camera", format="dshow",
                                       options={"video_size": "640x480", "framerate": "30"})
                elif system == "Darwin":
                    webcam = MediaPlayer("default:none", format="avfoundation",
                                       options={"video_size": "640x480", "framerate": "30"})
                else:
                    webcam = MediaPlayer("/dev/video0", format="v4l2",
                                       options={"video_size": "640x480", "framerate": "30"})
                
                # Verify webcam has video track
                if webcam and webcam.video:
                    logger.info("✓ Webcam initialized for WebRTC streaming")
                    webcam_initialized = True
                else:
                    raise RuntimeError("Webcam video track not available")
            except Exception as webcam_error:
                logger.warning(f"⚠ Webcam not available: {webcam_error}")
                webcam = None
            
            # Fallback to video file if webcam is not available
            if not webcam_initialized:
                video_file = Path(__file__).parent.parent / "input-video.mp4"
                if video_file.exists():
                    try:
                        logger.info(f"🔄 Using video file fallback: {video_file}")
                        webcam = MediaPlayer(
                            str(video_file),
                            loop=True,  # Loop the video indefinitely
                            options={"video_size": "640x480", "framerate": "30"}
                        )
                        if webcam and webcam.video:
                            logger.info("✓ Video file initialized for WebRTC streaming (looping)")
                            webcam_initialized = True
                        else:
                            raise RuntimeError("Video file track not available")
                    except Exception as video_error:
                        logger.error(f"❌ Failed to initialize video file: {video_error}")
                        webcam = None
                else:
                    logger.warning(f"⚠ Video file not found: {video_file}")
                    webcam = None
            
            if not webcam_initialized:
                logger.warning("⚠ No video source available. WebRTC will not stream live video.")
                
        except Exception as e:
            logger.error(f"❌ Error during video source initialization: {e}")
            webcam = None
        
        # Initialize surveillance components
        ring_buffer = RingBuffer(duration_seconds=5.0, fps=30.0)
        video_recorder = VideoRecorder()
        vlm_analyzer = MockVLM()
        mock_detector = MockDetector(detection_interval=(5, 10))
        
        event_manager = EventManager(
            db_session_factory=AsyncSessionLocal,
            ring_buffer=ring_buffer,
            video_recorder=video_recorder,
            vlm=vlm_analyzer
        )
        
        # Add event callback for WebSocket broadcasts
        event_manager.add_event_callback(broadcast_event_update)
        
        # Initialize frame capture if webcam is available
        if webcam and webcam.video:
            frame_capture = FrameCapture(relay, webcam)
            
            # Add ring buffer as consumer
            async def ring_buffer_consumer(frame_array, timestamp):
                # Get metadata from mock detector
                metadata, _ = mock_detector.process_frame()
                await ring_buffer.add_frame(metadata, frame_array)
            
            # Add video recorder as consumer (records when active)
            async def video_recorder_consumer(frame_array, timestamp):
                if video_recorder.current_recording:
                    await video_recorder.add_frame(frame_array)
            
            frame_capture.add_consumer(ring_buffer_consumer)
            frame_capture.add_consumer(video_recorder_consumer)
            
            # Start frame capture
            await frame_capture.start_capture()
            logger.info("✓ Frame capture started")
        else:
            logger.warning("⚠ Frame capture disabled (no webcam)")
        
        # Start detection loop
        asyncio.create_task(detection_loop())
        
        logger.info("✓ AI Surveillance System started successfully")
        
    except Exception as e:
        logger.error(f"❌ Startup failed: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down AI Surveillance System...")
    
    # Stop frame capture
    if frame_capture:
        await frame_capture.stop_capture()
    
    # Stop detector
    if mock_detector:
        mock_detector.stop()
    
    # Close all peer connections
    coros = [pc.close() for pc in pcs]
    await asyncio.gather(*coros)
    pcs.clear()
    
    logger.info("✓ Shutdown complete")


# Initialize FastAPI app
app = FastAPI(title="AI Surveillance System", lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def detection_loop():
    """Main detection loop - processes frames and broadcasts updates"""
    global mock_detector, ring_buffer, event_manager
    
    logger.info("🔍 Starting detection loop...")
    
    while True:
        try:
            # Process frame with mock detector (just for detection logic)
            metadata, has_new_detection = mock_detector.process_frame()
            
            # Note: Frames are now added to ring_buffer via frame_capture consumers
            # We just handle detection logic here
            
            # Broadcast detections to WebSocket clients
            if metadata.get("num_detections", 0) > 0:
                await broadcast_detection(metadata)
            
            # Handle detection event
            if has_new_detection:
                event_id = await event_manager.on_detection(metadata)
                if event_id:
                    logger.info(f"📹 New event created: {event_id}")
            
            # Simulate 30 FPS
            await asyncio.sleep(0.033)
            
        except Exception as e:
            logger.error(f"Error in detection loop: {e}")
            await asyncio.sleep(1)


async def broadcast_detection(metadata: dict):
    """Broadcast detection to all connected WebSocket clients"""
    message = {
        "type": "detection",
        "timestamp": datetime.utcnow().isoformat(),
        "detections": metadata.get("detections", []),
        "fps": metadata.get("fps", 30)
    }
    
    disconnected = set()
    for ws in detection_websockets:
        try:
            await ws.send_json(message)
        except:
            disconnected.add(ws)
    
    # Remove disconnected clients
    detection_websockets.difference_update(disconnected)


async def broadcast_event_update(event_type: str, event_data: dict):
    """Broadcast event updates to all connected WebSocket clients"""
    message = {
        "type": event_type,
        **event_data
    }
    
    disconnected = set()
    for ws in event_websockets:
        try:
            await ws.send_json(message)
        except:
            disconnected.add(ws)
    
    # Remove disconnected clients
    event_websockets.difference_update(disconnected)


# ========== WebRTC Endpoints (existing) ==========

@app.post("/offer")
async def offer(request: Request):
    """Handle WebRTC offer from client and return answer"""
    try:
        params = await request.json()
        offer_sdp = params.get("sdp")
        offer_type = params.get("type")
        
        if not offer_sdp or offer_type != "offer":
            return JSONResponse(status_code=400, content={"error": "Invalid offer format"})
        
        offer = RTCSessionDescription(sdp=offer_sdp, type=offer_type)
        pc = RTCPeerConnection()
        pcs.add(pc)
        
        @pc.on("connectionstatechange")
        async def on_connectionstatechange():
            if pc.connectionState in ["failed", "closed"]:
                await pc.close()
                pcs.discard(pc)
        
        # Add webcam video track if available
        if webcam and webcam.video:
            pc.addTrack(relay.subscribe(webcam.video))
        
        await pc.setRemoteDescription(offer)
        answer = await pc.createAnswer()
        await pc.setLocalDescription(answer)
        
        return JSONResponse(content={
            "sdp": pc.localDescription.sdp,
            "type": pc.localDescription.type
        })
        
    except Exception as e:
        logger.error(f"Error handling offer: {e}")
        return JSONResponse(status_code=500, content={"error": str(e)})


# ========== Event API Endpoints ==========

@app.get("/api/events")
async def get_events(limit: int = 50, offset: int = 0, status: str = None, search: str = None):
    """Get list of events with optional filtering"""
    async with AsyncSessionLocal() as session:
        query = select(Event).options(
            selectinload(Event.detections),
            selectinload(Event.vlm_analysis)
        ).order_by(desc(Event.timestamp))
        
        if status:
            query = query.where(Event.status == status)
        
        # Apply pagination
        query = query.limit(limit).offset(offset)
        
        result = await session.execute(query)
        events = result.scalars().all()
        
        # Convert to schemas
        event_list = []
        for event in events:
            # Build detections
            detections = [
                DetectionSchema(
                    track_id=det.track_id,
                    class_id=det.class_id,
                    class_name=det.class_name,
                    confidence=det.confidence,
                    bbox=[det.bbox_x1, det.bbox_y1, det.bbox_x2, det.bbox_y2]
                ) for det in event.detections
            ]
            
            # Build VLM analysis if available
            vlm_analysis = None
            if event.vlm_analysis:
                vlm = event.vlm_analysis
                vlm_analysis = WildlifeSchema(
                    is_animal=vlm.is_animal,
                    common_name=vlm.common_name,
                    scientific_name=vlm.scientific_name,
                    description=vlm.description,
                    habitat=vlm.habitat,
                    behavior=vlm.behavior,
                    safety_info=vlm.safety_info,
                    conservation_status=vlm.conservation_status,
                    is_dangerous=vlm.is_dangerous
                )
            
            event_schema = EventSchema(
                event_id=event.event_id,
                timestamp=event.timestamp,
                status=event.status,
                clip_path=event.clip_path,
                thumbnail_path=event.thumbnail_path,
                duration=event.duration,
                camera_id=event.camera_id,
                detections=detections,
                vlm_analysis=vlm_analysis
            )
            event_list.append(event_schema)
        
        return {"events": [e.dict() for e in event_list], "total": len(event_list)}


@app.get("/api/events/{event_id}")
async def get_event(event_id: str):
    """Get detailed information about a specific event"""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Event).options(
                selectinload(Event.detections),
                selectinload(Event.vlm_analysis)
            ).where(Event.event_id == event_id)
        )
        event = result.scalar_one_or_none()
        
        if not event:
            return JSONResponse(status_code=404, content={"error": "Event not found"})
        
        # Build response (same as above)
        detections = [
            DetectionSchema(
                track_id=det.track_id,
                class_id=det.class_id,
                class_name=det.class_name,
                confidence=det.confidence,
                bbox=[det.bbox_x1, det.bbox_y1, det.bbox_x2, det.bbox_y2]
            ) for det in event.detections
        ]
        
        vlm_analysis = None
        if event.vlm_analysis:
            vlm = event.vlm_analysis
            vlm_analysis = WildlifeSchema(
                is_animal=vlm.is_animal,
                common_name=vlm.common_name,
                scientific_name=vlm.scientific_name,
                description=vlm.description,
                habitat=vlm.habitat,
                behavior=vlm.behavior,
                safety_info=vlm.safety_info,
                conservation_status=vlm.conservation_status,
                is_dangerous=vlm.is_dangerous
            )
        
        event_schema = EventSchema(
            event_id=event.event_id,
            timestamp=event.timestamp,
            status=event.status,
            clip_path=event.clip_path,
            thumbnail_path=event.thumbnail_path,
            duration=event.duration,
            camera_id=event.camera_id,
            detections=detections,
            vlm_analysis=vlm_analysis
        )
        
        return event_schema.dict()


@app.get("/api/events/{event_id}/clip")
async def get_event_clip(event_id: str):
    """Stream event video clip"""
    from fastapi.responses import FileResponse
    from pathlib import Path
    
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Event).where(Event.event_id == event_id)
        )
        event = result.scalar_one_or_none()
        
        if not event or not event.clip_path:
            return JSONResponse(status_code=404, content={"error": "Clip not found"})
        
        clip_path = Path(event.clip_path)
        
        if not clip_path.exists() or clip_path.stat().st_size == 0:
            return JSONResponse(status_code=404, content={"error": "Video file not found or empty"})
        
        # Stream the video file
        return FileResponse(
            path=str(clip_path),
            media_type="video/mp4",
            filename=f"{event_id}.mp4"
        )


@app.get("/api/events/{event_id}/thumbnail")
async def get_event_thumbnail(event_id: str):
    """Get event thumbnail image"""
    from fastapi.responses import FileResponse
    from pathlib import Path
    
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Event).where(Event.event_id == event_id)
        )
        event = result.scalar_one_or_none()
        
        if not event or not event.thumbnail_path:
            return JSONResponse(status_code=404, content={"error": "Thumbnail not found"})
        
        thumb_path = Path(event.thumbnail_path)
        
        if not thumb_path.exists() or thumb_path.stat().st_size == 0:
            return JSONResponse(status_code=404, content={"error": "Thumbnail file not found or empty"})
        
        # Return the thumbnail image
        return FileResponse(
            path=str(thumb_path),
            media_type="image/jpeg",
            filename=f"{event_id}_thumb.jpg"
        )


@app.get("/api/stats")
async def get_stats():
    """Get statistics for dashboard"""
    async with AsyncSessionLocal() as session:
        now = datetime.utcnow()
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_ago = now - timedelta(days=7)
        month_ago = now - timedelta(days=30)
        
        # Count events
        total_today_result = await session.execute(
            select(func.count(Event.id)).where(Event.timestamp >= today)
        )
        total_today = total_today_result.scalar() or 0
        
        total_week_result = await session.execute(
            select(func.count(Event.id)).where(Event.timestamp >= week_ago)
        )
        total_week = total_week_result.scalar() or 0
        
        total_month_result = await session.execute(
            select(func.count(Event.id)).where(Event.timestamp >= month_ago)
        )
        total_month = total_month_result.scalar() or 0
        
        # Get detections by type
        detections_result = await session.execute(
            select(Detection.class_name, func.count(Detection.id))
            .join(Event)
            .where(Event.timestamp >= week_ago)
            .group_by(Detection.class_name)
        )
        detections_by_type = dict(detections_result.all())
        
        # Count dangerous alerts
        dangerous_result = await session.execute(
            select(func.count(VLMAnalysis.id))
            .where(VLMAnalysis.is_dangerous == True)
            .where(VLMAnalysis.analyzed_at >= week_ago)
        )
        dangerous_alerts = dangerous_result.scalar() or 0
        
        # Get recent events
        recent_result = await session.execute(
            select(Event).order_by(desc(Event.timestamp)).limit(5)
        )
        recent_events = recent_result.scalars().all()
        
        return {
            "total_events_today": total_today,
            "total_events_week": total_week,
            "total_events_month": total_month,
            "detections_by_type": detections_by_type,
            "dangerous_alerts": dangerous_alerts,
            "recent_events": [
                {"event_id": e.event_id, "timestamp": e.timestamp.isoformat(), "status": e.status}
                for e in recent_events
            ]
        }


# ========== WebSocket Endpoints ==========

@app.websocket("/ws/detections")
async def websocket_detections(websocket: WebSocket):
    """WebSocket for real-time detection stream"""
    await websocket.accept()
    detection_websockets.add(websocket)
    logger.info("🔌 Detection WebSocket connected")
    
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        detection_websockets.discard(websocket)
        logger.info("🔌 Detection WebSocket disconnected")


@app.websocket("/ws/events")
async def websocket_events(websocket: WebSocket):
    """WebSocket for real-time event notifications"""
    await websocket.accept()
    event_websockets.add(websocket)
    logger.info("🔌 Event WebSocket connected")
    
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        event_websockets.discard(websocket)
        logger.info("🔌 Event WebSocket disconnected")


# ========== Frontend Endpoint ==========

@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    """Serve the Vue.js frontend"""
    try:
        from pathlib import Path
        frontend_path = Path(__file__).parent.parent / "frontend" / "index.html"
        with open(frontend_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(
            content="<h1>Frontend not found</h1><p>Please ensure frontend/index.html exists</p>",
            status_code=404
        )


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "active_webrtc_connections": len(pcs),
        "detection_websockets": len(detection_websockets),
        "event_websockets": len(event_websockets),
        "webcam_available": webcam is not None
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")

