"""
WebRTC Webcam Streaming Server using FastAPI and aiortc

This server captures webcam video and streams it to connected clients via WebRTC.
It uses HTTP POST endpoints for signaling (offer/answer exchange).
"""

import asyncio
import json
import logging
import platform
from typing import Set
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from aiortc import RTCPeerConnection, RTCSessionDescription
from aiortc.contrib.media import MediaPlayer, MediaRelay

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global state
pcs: Set[RTCPeerConnection] = set()
relay = None
webcam = None


def initialize_webcam():
    """Initialize webcam based on platform, fallback to video file if not available"""
    global webcam
    
    if webcam is not None:
        return webcam
    
    from pathlib import Path
    
    system = platform.system()
    logger.info(f"Initializing webcam for platform: {system}")
    webcam_initialized = False
    
    # Try to initialize webcam
    try:
        if system == "Darwin":  # macOS
            webcam = MediaPlayer(
                "default:none",
                format="avfoundation",
                options={"video_size": "640x480", "framerate": "30"}
            )
        elif system == "Windows":
            # Common Windows webcam names
            webcam_names = [
                "Integrated Camera",
                "USB Camera",
                "HD Webcam",
                "Webcam"
            ]
            
            # Try different webcam names
            for name in webcam_names:
                try:
                    logger.info(f"Trying webcam: {name}")
                    webcam = MediaPlayer(
                        f"video={name}",
                        format="dshow",
                        options={"video_size": "640x480", "framerate": "30"}
                    )
                    logger.info(f"Successfully initialized webcam: {name}")
                    break
                except Exception as e:
                    logger.warning(f"Failed to initialize {name}: {e}")
                    continue
            
            if webcam is None:
                # Fallback: try default device
                logger.info("Trying default video device")
                try:
                    webcam = MediaPlayer(
                        "video=0",
                        format="dshow",
                        options={"video_size": "640x480", "framerate": "30"}
                    )
                except Exception as e:
                    logger.warning(f"Failed to initialize default device: {e}")
        else:  # Linux
            webcam = MediaPlayer(
                "/dev/video0",
                format="v4l2",
                options={"video_size": "640x480", "framerate": "30"}
            )
        
        if webcam and webcam.video:
            logger.info("Webcam initialized successfully")
            webcam_initialized = True
        else:
            raise RuntimeError("Webcam video track not available")
            
    except Exception as e:
        logger.warning(f"Webcam not available: {e}")
        webcam = None
    
    # Fallback to video file if webcam is not available
    if not webcam_initialized:
        video_file = Path(__file__).parent / "input-video.mp4"
        if video_file.exists():
            try:
                logger.info(f"Using video file fallback: {video_file}")
                webcam = MediaPlayer(
                    str(video_file),
                    loop=True,  # Loop the video indefinitely
                    options={"video_size": "640x480", "framerate": "30"}
                )
                if webcam and webcam.video:
                    logger.info("Video file initialized successfully (looping)")
                    webcam_initialized = True
                else:
                    raise RuntimeError("Video file track not available")
            except Exception as video_error:
                logger.error(f"Failed to initialize video file: {video_error}")
                webcam = None
        else:
            logger.warning(f"Video file not found: {video_file}")
            webcam = None
    
    if not webcam_initialized:
        logger.error("Could not initialize webcam or video file")
        return None
    
    return webcam


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - startup and shutdown events"""
    global relay, webcam
    
    # Startup
    try:
        logger.info("Starting server...")
        # Initialize webcam (with fallback to video file)
        try:
            webcam = initialize_webcam()
        except Exception as e:
            logger.error(f"Failed to initialize video source: {e}")
            webcam = None
        
        # Initialize media relay for efficient multi-client streaming
        relay = MediaRelay()
        
        if webcam:
            logger.info("Server startup complete")
        else:
            logger.warning("Server started but no video source available")
    except Exception as e:
        logger.error(f"Startup failed: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down server...")
    
    # Close all peer connections
    coros = [pc.close() for pc in pcs]
    await asyncio.gather(*coros)
    pcs.clear()
    
    logger.info("All peer connections closed")


# Initialize FastAPI app with lifespan
app = FastAPI(title="WebRTC Webcam Streaming Server", lifespan=lifespan)

# Add CORS middleware for cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_class=HTMLResponse)
async def serve_client():
    """Serve the HTML client"""
    try:
        with open("webrtc_client.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(
            content="<h1>Client not found</h1><p>Please ensure webrtc_client.html is in the same directory</p>",
            status_code=404
        )


@app.post("/offer")
async def offer(request: Request):
    """
    Handle WebRTC offer from client and return answer
    
    Receives SDP offer from client, creates peer connection,
    adds webcam video track, and returns SDP answer
    """
    try:
        params = await request.json()
        offer_sdp = params.get("sdp")
        offer_type = params.get("type")
        
        if not offer_sdp or offer_type != "offer":
            return JSONResponse(
                status_code=400,
                content={"error": "Invalid offer format"}
            )
        
        # Create RTCSessionDescription from offer
        offer = RTCSessionDescription(sdp=offer_sdp, type=offer_type)
        
        # Create peer connection
        pc = RTCPeerConnection()
        pcs.add(pc)
        
        logger.info(f"Created peer connection. Total connections: {len(pcs)}")
        
        @pc.on("connectionstatechange")
        async def on_connectionstatechange():
            """Handle connection state changes"""
            logger.info(f"Connection state: {pc.connectionState}")
            
            if pc.connectionState == "failed":
                logger.warning("Connection failed, closing peer connection")
                await pc.close()
                pcs.discard(pc)
            elif pc.connectionState == "closed":
                logger.info("Connection closed")
                pcs.discard(pc)
        
        @pc.on("iceconnectionstatechange")
        async def on_iceconnectionstatechange():
            """Handle ICE connection state changes"""
            logger.info(f"ICE connection state: {pc.iceConnectionState}")
            
            if pc.iceConnectionState == "failed":
                logger.warning("ICE connection failed")
                await pc.close()
                pcs.discard(pc)
        
        @pc.on("track")
        def on_track(track):
            """Handle incoming tracks (if client sends any)"""
            logger.info(f"Receiving {track.kind} track from client")
            
            @track.on("ended")
            async def on_ended():
                logger.info(f"Track {track.kind} ended")
        
        # Add webcam video track to peer connection using relay
        if webcam and webcam.video:
            video_track = relay.subscribe(webcam.video)
            pc.addTrack(video_track)
            logger.info("Added webcam video track to peer connection")
        else:
            logger.error("No webcam video available")
            return JSONResponse(
                status_code=500,
                content={"error": "Webcam not available"}
            )
        
        # Handle the offer and create answer
        await pc.setRemoteDescription(offer)
        answer = await pc.createAnswer()
        await pc.setLocalDescription(answer)
        
        logger.info("Created and set answer")
        
        # Return answer to client
        return JSONResponse(
            content={
                "sdp": pc.localDescription.sdp,
                "type": pc.localDescription.type
            }
        )
        
    except Exception as e:
        logger.error(f"Error handling offer: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": f"Internal server error: {str(e)}"}
        )


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "active_connections": len(pcs),
        "webcam_initialized": webcam is not None
    }


if __name__ == "__main__":
    # Run the server
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )

