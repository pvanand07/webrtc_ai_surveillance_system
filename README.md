# WebRTC Webcam Streaming

A production-ready WebRTC solution for streaming webcam video from a FastAPI backend to an HTML frontend using the aiortc library.

## Features

- ✅ Real-time webcam video streaming via WebRTC
- ✅ Multi-client support with MediaRelay
- ✅ Platform-specific webcam initialization (Windows/Linux/macOS)
- ✅ Production-ready error handling and reconnection logic
- ✅ Connection state monitoring
- ✅ Clean and modern UI
- ✅ CORS support for cross-origin requests
- ✅ Graceful shutdown handling

## Architecture

The solution uses HTTP POST endpoints for WebRTC signaling (offer/answer exchange):

```
┌─────────────┐         HTTP POST          ┌──────────────┐
│   Browser   │ ──────── /offer ─────────> │   FastAPI    │
│  (Frontend) │ <─────── Response ──────── │   Backend    │
│             │         (SDP Answer)       │              │
└─────────────┘                             └──────────────┘
      │                                            │
      │                                            │
      └────────── WebRTC Media Stream ─────────────┘
              (Video from Webcam)
```

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements_webrtc.txt
```

### 2. Required Dependencies

- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `aiortc` - WebRTC implementation
- `aiohttp` - Async HTTP client/server
- `python-multipart` - Form data handling
- `av` - PyAV for media handling

## Usage

### Start the Server

```bash
cd webrtc_streaming
python webrtc_server.py
```

The server will start on `http://localhost:8000`

### Access the Client

Open your browser and navigate to:

```
http://localhost:8000
```

The HTML client will be served automatically from the root endpoint.

### API Endpoints

- **GET `/`** - Serves the HTML client interface
- **POST `/offer`** - WebRTC signaling endpoint (receives offer, returns answer)
- **GET `/health`** - Health check endpoint

## How It Works

1. **Client Side:**
   - HTML page loads and displays video player
   - User clicks "Connect" button
   - JavaScript creates RTCPeerConnection
   - Generates SDP offer
   - Sends offer to backend via HTTP POST

2. **Server Side:**
   - Receives SDP offer
   - Creates RTCPeerConnection
   - Adds webcam video track (using MediaRelay)
   - Generates SDP answer
   - Returns answer to client

3. **Connection:**
   - Client receives answer
   - Sets remote description
   - WebRTC peer connection established
   - Video streams from server to client

## Platform-Specific Notes

### Windows
- Uses DirectShow (`dshow`) for webcam capture
- Attempts common webcam names: "Integrated Camera", "USB Camera", etc.
- Falls back to default device if named devices fail

### Linux
- Uses Video4Linux2 (`v4l2`)
- Default device: `/dev/video0`

### macOS
- Uses AVFoundation (`avfoundation`)
- Default device: `default:none`

## Configuration

### Video Settings

Edit the `options` parameter in `webrtc_server.py`:

```python
options={"video_size": "640x480", "framerate": "30"}
```

Supported resolutions:
- `640x480` (default)
- `1280x720` (HD)
- `1920x1080` (Full HD)

### Server Settings

Edit the `uvicorn.run()` parameters:

```python
uvicorn.run(
    app,
    host="0.0.0.0",  # Listen on all interfaces
    port=8000,       # Port number
    log_level="info" # Logging level
)
```

## Troubleshooting

### Webcam Not Found

**Error:** `Could not initialize webcam`

**Solutions:**
1. Check if webcam is connected and working
2. Verify webcam permissions (Windows Settings > Privacy > Camera)
3. Try listing available cameras:

**Windows PowerShell:**
```powershell
# List DirectShow devices
ffmpeg -list_devices true -f dshow -i dummy
```

**Linux:**
```bash
# List V4L2 devices
v4l2-ctl --list-devices
ls /dev/video*
```

### Connection Failed

**Error:** `Connection failed` or `ICE connection failed`

**Solutions:**
1. Check firewall settings
2. Ensure server is running on correct port
3. Try with different browser
4. Check browser console for detailed errors

### No Video Stream

**Symptoms:** Connection succeeds but no video appears

**Solutions:**
1. Check browser permissions for media playback
2. Verify webcam LED is on (indicates active capture)
3. Check server logs for errors
4. Try disconnecting and reconnecting

## Development

### Enable Debug Logging

In `webrtc_server.py`, change logging level:

```python
logging.basicConfig(level=logging.DEBUG)
```

### CORS Configuration

For production, specify allowed origins:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],  # Specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Security Considerations

For production deployment:

1. **Use HTTPS:** WebRTC requires HTTPS in production
2. **Restrict CORS:** Limit allowed origins
3. **Add Authentication:** Protect endpoints
4. **Use TURN Server:** For NAT traversal
5. **Rate Limiting:** Prevent abuse

## License

This is a sample project for educational purposes.

## Resources

- [aiortc Documentation](https://aiortc.readthedocs.io/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [WebRTC API](https://developer.mozilla.org/en-US/docs/Web/API/WebRTC_API)

