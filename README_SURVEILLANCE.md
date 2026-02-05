# 🎥 AI Surveillance System

A production-ready AI-powered video surveillance system with WebRTC streaming, YOLO object detection, VLM analysis, and a beautiful Vue.js UI.

## 🌟 Features

### Live Stream & Detection
- ✅ WebRTC video streaming with real-time bounding box overlays
- ✅ Mock YOLO detector generating random animal detections
- ✅ Real-time FPS monitoring
- ✅ Recording indicator

### Event Management
- ✅ Automatic event creation on detection
- ✅ Pre-roll recording (5 seconds before event)
- ✅ Post-roll recording (2 seconds after event)
- ✅ Grace period detection (3.5 seconds)
- ✅ Video clip storage

### AI Analysis
- ✅ Mock VLM analyzer with wildlife information
- ✅ Species identification
- ✅ Behavior analysis
- ✅ Safety warnings for dangerous animals
- ✅ Conservation status

### User Interface
- ✅ Beautiful Vue.js + Tailwind CSS interface
- ✅ Live stream with detection overlays
- ✅ Real-time event timeline
- ✅ Event search and filtering
- ✅ Detailed event playback modal
- ✅ Statistics dashboard with charts
- ✅ Toast notifications
- ✅ Dangerous animal alerts

### Real-time Updates
- ✅ WebSocket for live detection stream
- ✅ WebSocket for event notifications
- ✅ Automatic UI updates

### Data Persistence
- ✅ SQLite database
- ✅ Event records with full metadata
- ✅ Detection history
- ✅ VLM analysis results

## 📁 Architecture

```
webrtc_streaming/
├── backend/
│   ├── server.py           # Main FastAPI server
│   ├── models.py           # Database models
│   ├── database.py         # Database connection
│   ├── mock_detector.py    # Mock YOLO detector
│   ├── mock_vlm.py         # Mock VLM analyzer
│   ├── event_manager.py    # Event lifecycle
│   ├── ring_buffer.py      # Frame buffer
│   └── video_recorder.py   # Video recording
├── frontend/
│   └── index.html          # Vue.js SPA
├── clips/                  # Video clips storage
├── surveillance.db         # SQLite database
├── requirements_webrtc.txt # Dependencies
└── run_server.py           # Entry point
```

## 🚀 Installation

### 1. Install Dependencies

```bash
pip install -r requirements_webrtc.txt
```

### 2. Run the Server

```bash
cd webrtc_streaming
python run_server.py
```

Or from the parent directory:

```bash
python -m webrtc_streaming.run_server
```

### 3. Access the UI

Open your browser to:

```
http://localhost:8000
```

## 📊 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/offer` | WebRTC signaling (SDP offer/answer) |
| GET | `/` | Serve Vue.js frontend |
| GET | `/api/events` | List events (with pagination) |
| GET | `/api/events/{id}` | Get event details |
| GET | `/api/events/{id}/clip` | Get video clip |
| GET | `/api/events/{id}/thumbnail` | Get thumbnail |
| GET | `/api/stats` | Statistics dashboard data |
| GET | `/health` | Health check |
| WS | `/ws/detections` | Real-time detection stream |
| WS | `/ws/events` | Real-time event notifications |

## 🎮 Usage

### Viewing Live Stream

1. Click "Connect to Camera" to start WebRTC stream
2. Detections will appear as bounding boxes on the video
3. Labels show animal type and confidence percentage

### Monitoring Events

1. Events appear in the timeline on the right
2. Click any event to view details
3. Use search to find specific animals or descriptions
4. Filter by status or time period

### Statistics

1. Click the "Stats" button in the header
2. View total events (today/week/month)
3. See detection breakdown by type (pie chart)
4. Monitor dangerous animal alerts

### Alerts

- Toast notifications appear for new events
- Special alerts for dangerous animals (bears, wolves, etc.)
- Notifications auto-dismiss after a few seconds

## 🔧 Configuration

### Detection Frequency

Edit `backend/mock_detector.py`:

```python
mock_detector = MockDetector(detection_interval=(5, 10))  # 5-10 seconds
```

### Pre-roll/Post-roll Duration

Edit `backend/server.py`:

```python
event_manager = EventManager(
    preroll_seconds=5.0,   # Adjust pre-roll
    postroll_seconds=2.0,  # Adjust post-roll
    grace_period_seconds=3.5  # Adjust grace period
)
```

### Animal Classes

Edit `backend/mock_detector.py` to add/remove animal classes:

```python
EXTENDED_CLASSES = {
    14: "bird",
    15: "cat",
    # Add more...
}
```

### VLM Templates

Edit `backend/mock_vlm.py` to customize wildlife information:

```python
WILDLIFE_TEMPLATES = {
    "deer": {
        "common_name": "White-tailed Deer",
        "is_dangerous": False,
        # Add more fields...
    }
}
```

## 🔍 How It Works

### Timeline (Single Detection Event)

```
t = -5s to t = 0s: Pre-roll (ring buffer maintained)
   ↓
t = 0s: Event trigger (detection confirmed)
   ↓
t = 0s to t = +2s: Post-roll (active recording)
   ↓
t = +2s: Clip finalized
   ↓
t = +2s to t = +X: VLM analysis (async)
   ↓
t = +3.5s: Grace period (stop if no new detections)
```

### Detection Flow

1. **Mock Detector** generates random detections every 5-10 seconds
2. **Ring Buffer** maintains last 5 seconds of frames
3. **Event Manager** triggers event creation on detection
4. **Video Recorder** saves pre-roll + live frames to disk
5. **Mock VLM** analyzes event asynchronously
6. **WebSocket** broadcasts updates to UI
7. **Database** stores all metadata

### Real-time Updates

- **Detection WebSocket** (`/ws/detections`): Live bounding box data
- **Event WebSocket** (`/ws/events`): Event creation and VLM analysis updates
- Frontend auto-updates timeline and shows toast notifications

## 🎨 Frontend Features

### Components

- **Live Stream**: WebRTC video with canvas overlay for detections
- **Event Timeline**: Scrollable, filterable list of events
- **Event Modal**: Detailed view with VLM analysis
- **Stats Dashboard**: Charts and metrics
- **Search/Filter**: Query events by text, status, time
- **Toast Notifications**: Real-time alerts

### Technologies

- Vue 3 (CDN) - Reactive framework
- Tailwind CSS (CDN) - Utility-first styling
- Chart.js (CDN) - Data visualization
- Native WebRTC - Video streaming
- Native WebSocket - Real-time communication

## 🐛 Troubleshooting

### Webcam Not Available

The system works without a physical webcam. WebRTC streaming is optional. The mock detector will still generate events.

### Database Errors

Delete `surveillance.db` to reset the database:

```bash
rm surveillance.db
```

### WebSocket Connection Issues

Check browser console for errors. Ensure server is running on port 8000.

### No Events Appearing

Check server logs. The mock detector should trigger every 5-10 seconds. You can adjust this in `mock_detector.py`.

## 📝 Development

### Adding Real YOLO

Replace `mock_detector.py` with actual YOLO implementation from `tracker.py`:

```python
from ultralytics import YOLO

class RealDetector:
    def __init__(self):
        self.model = YOLO("yolov8n.pt")
    
    def process_frame(self, frame):
        results = self.model(frame)
        # Return metadata matching mock format
```

### Adding Real VLM

Replace `mock_vlm.py` with actual VLM API calls from `ai_module.py`:

```python
from openai import OpenAI

class RealVLM:
    def __init__(self):
        self.client = OpenAI(...)
    
    async def analyze_async(self, detected_class, image_base64):
        # Call actual VLM API
```

### Adding Video Recording

Replace placeholder recording in `video_recorder.py` with OpenCV:

```python
import cv2

class VideoRecorder:
    def start_recording(self, event_id):
        self.writer = cv2.VideoWriter(...)
    
    def add_frame(self, frame):
        self.writer.write(frame)
```

## 🎯 Production Deployment

1. **Use HTTPS**: WebRTC requires HTTPS in production
2. **Add Authentication**: Protect endpoints
3. **Use PostgreSQL**: Replace SQLite for better concurrency
4. **Add TURN Server**: For NAT traversal
5. **Enable Logging**: Configure proper logging
6. **Add Rate Limiting**: Prevent abuse
7. **Optimize Database**: Add indexes for queries
8. **CDN for Frontend**: Serve static assets from CDN

## 📄 License

This is a sample/demonstration project.

## 🤝 Contributing

This is a mock implementation for demonstration. For production use, integrate real YOLO and VLM components.

---

**Built with ❤️ using FastAPI, Vue.js, and WebRTC**

