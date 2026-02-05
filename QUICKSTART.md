# 🚀 Quick Start Guide

## Installation & Running (3 Steps)

### 1. Install Dependencies

```bash
cd webrtc_streaming
pip install -r requirements_webrtc.txt
```

### 2. Run the Server

```bash
python run_server.py
```

You should see:
```
======================================================================
🎥 AI SURVEILLANCE SYSTEM
======================================================================
Starting server on http://localhost:8000
Press CTRL+C to stop
======================================================================
INFO:     Started server process
INFO:     Application startup complete
INFO:     Uvicorn running on http://0.0.0.0:8000
✓ Database initialized
✓ Webcam initialized for WebRTC streaming (or warning if not available)
✓ Video recorder initialized
✓ AI Surveillance System started successfully
🔍 Starting detection loop...
```

### 3. Open the UI

Navigate to: **http://localhost:8000**

## What You'll See

1. **Live Stream Section** (left)
   - Video feed (if webcam available) or placeholder
   - "Connect to Camera" button
   - Real-time detection overlays
   - FPS counter
   - Recording indicator

2. **Event Timeline** (right)
   - Search bar
   - Status and time filters
   - Scrollable list of events
   - Event cards with animal emojis

3. **Header**
   - Stats button (opens dashboard)
   - Connection status indicator

## How to Use

### Watch Live Detections

1. Click "Connect to Camera" (optional - works without webcam)
2. Mock detector will automatically generate random animal detections every 5-10 seconds
3. Bounding boxes and labels appear on the video
4. Toast notifications appear for new events

### View Events

1. Events appear automatically in the timeline (right side)
2. Click any event card to see full details
3. Modal shows:
   - Video clip placeholder
   - Event metadata (ID, timestamp, duration)
   - AI analysis results
   - Safety warnings
   - All detections

### Search & Filter

1. Type in search box to filter events
2. Use status dropdown: All/Recording/Analyzing/Completed
3. Use time dropdown: All Time/Today/This Week

### View Statistics

1. Click "Stats" button in header
2. See metrics:
   - Total events (today/week/month)
   - Dangerous animal alerts
   - Detection breakdown (pie chart)
   - Recent activity

## Expected Behavior

- **Every 5-10 seconds**: Mock detector generates a random animal detection
- **Immediately**: Event created, recording starts, toast notification
- **~2 seconds later**: Recording finalizes, VLM analysis begins
- **~3-5 seconds later**: VLM analysis completes, event updated with wildlife info
- **Continuously**: WebSocket updates keep UI in sync

## Mock Animals

The system will randomly detect:
- 🦌 Deer
- 🐻 Bear (dangerous)
- 🐱 Cat
- 🐕 Dog
- 🐦 Bird
- 🐘 Elephant (dangerous)
- 🦓 Zebra
- 🦒 Giraffe
- 🐺 Wolf (dangerous)
- 🦊 Fox
- 🦝 Raccoon
- 🐿️ Squirrel

**Dangerous animals** (Bear, Wolf, Elephant, Zebra, Giraffe) trigger red alerts!

## Troubleshooting

### "Webcam not available" warning
✅ **Normal!** The system works fine without a webcam. Mock detector still runs.

### No events appearing
- Wait 5-10 seconds for first detection
- Check browser console (F12) for WebSocket connection
- Check terminal for server logs

### WebSocket not connecting
- Ensure server is running on port 8000
- Try refreshing the page
- Check firewall settings

### Database errors
Delete and restart:
```bash
rm surveillance.db
python run_server.py
```

## API Testing

Test endpoints with curl:

```bash
# Health check
curl http://localhost:8000/health

# Get events
curl http://localhost:8000/api/events

# Get stats
curl http://localhost:8000/api/stats

# Get specific event
curl http://localhost:8000/api/events/{event_id}
```

## Next Steps

1. ✅ Watch it run for a few minutes
2. ✅ Explore the UI features
3. ✅ Check the stats dashboard
4. ✅ Test search and filters
5. ✅ Review the code in `backend/` and `frontend/`

## Customization

### Change detection frequency
Edit `backend/server.py`:
```python
mock_detector = MockDetector(detection_interval=(2, 5))  # 2-5 seconds instead
```

### Add more animal types
Edit `backend/mock_detector.py`:
```python
EXTENDED_CLASSES = {
    # Add your animals here
}
```

### Customize wildlife info
Edit `backend/mock_vlm.py`:
```python
WILDLIFE_TEMPLATES = {
    "your_animal": {
        "common_name": "...",
        "description": "...",
        # etc.
    }
}
```

---

**That's it! You're running a complete AI surveillance system! 🎉**

For more details, see [README_SURVEILLANCE.md](README_SURVEILLANCE.md)

