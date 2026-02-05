# Testing Guide: Video Recording Implementation

This guide provides comprehensive testing instructions for the hybrid MediaRelay video recording system.

## Architecture Overview

The system now captures real video frames from the webcam and:
1. Stores frames in a ring buffer (for pre-roll)
2. Records actual video clips with OpenCV VideoWriter
3. Generates real thumbnails from recorded frames
4. Streams clips to the frontend via HTTP

## Components

### Core Components
- **FrameCapture**: Captures frames from MediaRelay and distributes to consumers
- **RingBuffer**: Stores last 5 seconds of frames for pre-roll
- **VideoRecorder**: Encodes video to MP4 and generates thumbnails
- **EventManager**: Coordinates recording lifecycle
- **Frontend**: Displays live video, thumbnails, and recorded clips

### Data Flow

```
Webcam → MediaPlayer → MediaRelay → FrameCapture
                                      ↓
                            +---------+---------+
                            ↓                   ↓
                       RingBuffer        VideoRecorder
                            ↓                   ↓
                       Pre-roll           Live Recording
                            ↓                   ↓
                       EventManager ← Finalized Clip
                                      ↓
                                  Database
                                      ↓
                                Frontend (HTTP Streaming)
```

## Installation

1. **Install dependencies:**
   ```bash
   cd webrtc_streaming
   pip install -r requirements_webrtc.txt
   ```

2. **Verify OpenCV installation:**
   ```bash
   python -c "import cv2; print(cv2.__version__)"
   ```

3. **Check webcam availability:**
   - Windows: Device Manager → Cameras
   - Linux: `ls /dev/video*`
   - macOS: System Preferences → Camera

## Running the System

1. **Start the server:**
   ```bash
   cd webrtc_streaming
   python run_server.py
   ```

2. **Open the frontend:**
   - Navigate to: http://localhost:8000
   - You should see the live WebRTC stream

3. **Check logs for confirmation:**
   ```
   ✓ Webcam initialized for WebRTC streaming
   ✓ Video recorder initialized (clips dir: ...)
   ✓ Frame capture started
   🔍 Starting detection loop...
   ✓ AI Surveillance System started successfully
   ```

## Test Cases

### Test 1: Frame Capture ✓

**Objective:** Verify frames are captured from webcam

**Steps:**
1. Start the server
2. Check logs for "✓ Frame capture started"
3. Open browser to http://localhost:8000
4. Verify live video stream is working

**Expected Result:**
- Live video displays in browser
- No frame drop warnings in logs
- Smooth 30fps playback

**Verification:**
```bash
# Check logs for frame capture messages
grep "Frame capture" logs.txt
```

---

### Test 2: Ring Buffer with Frame Data ✓

**Objective:** Verify ring buffer stores actual frame data

**Steps:**
1. Start server and wait 10 seconds
2. Trigger a detection event
3. Check logs for pre-roll frame count

**Expected Result:**
- Log shows: "📹 Added X pre-roll frames to evt_..."
- X should be ~150 frames (5 seconds @ 30fps)

**Verification:**
```python
# In Python console connected to system:
frames = await ring_buffer.get_frames_as_numpy(5.0)
print(f"Ring buffer has {len(frames)} frames")
print(f"Frame shape: {frames[0].shape}")  # Should be (480, 640, 3)
```

---

### Test 3: Video Recording ✓

**Objective:** Verify video clips are created and playable

**Steps:**
1. Start server
2. Wait for automatic detection (~5-10 seconds)
3. Check for new files in `clips/` directory
4. Verify event in frontend timeline

**Expected Result:**
- `.mp4` file created: `clips/evt_XXXXX.mp4`
- `_thumb.jpg` file created: `clips/evt_XXXXX_thumb.jpg`
- Log shows: "✅ Finalized recording: evt_XXX (Xs, Y frames)"

**Manual Verification:**
```bash
# List clips directory
ls -lh webrtc_streaming/clips/

# Play video (requires media player)
vlc webrtc_streaming/clips/evt_*.mp4
# or
ffplay webrtc_streaming/clips/evt_*.mp4

# Check video properties
ffprobe webrtc_streaming/clips/evt_*.mp4
```

**Expected Video Properties:**
- Container: MP4
- Codec: H.264 or MPEG4
- Resolution: 640x480
- FPS: 30
- Duration: ~7 seconds (5s pre-roll + 2s post-roll)

---

### Test 4: Thumbnail Generation ✓

**Objective:** Verify thumbnails are created correctly

**Steps:**
1. Trigger an event (wait for detection)
2. Check `clips/` directory for `_thumb.jpg` file
3. Open thumbnail in image viewer

**Expected Result:**
- JPEG file created
- Size: 320x240 pixels
- Shows frame from video recording
- File size: ~10-30KB

**Verification:**
```bash
# Check thumbnail dimensions
identify webrtc_streaming/clips/evt_*_thumb.jpg
# Output should show: JPEG 320x240

# View thumbnail
open webrtc_streaming/clips/evt_*_thumb.jpg  # macOS
xdg-open webrtc_streaming/clips/evt_*_thumb.jpg  # Linux
start webrtc_streaming/clips/evt_*_thumb.jpg  # Windows
```

---

### Test 5: Frontend Video Streaming ✓

**Objective:** Verify videos stream to frontend

**Steps:**
1. Open http://localhost:8000 in browser
2. Wait for event to complete (status: "completed")
3. Click on event in timeline
4. Modal should open with video player

**Expected Result:**
- Video player displays with controls
- Video plays when clicked
- Seeking works (can skip forward/backward)
- Duration matches recorded clip

**Browser Console Check:**
```javascript
// Open browser console (F12)
// Check for errors loading video
// Network tab should show:
// GET /api/events/evt_XXX/clip → 200 OK
// Content-Type: video/mp4
```

---

### Test 6: Thumbnail Display in Timeline ✓

**Objective:** Verify thumbnails display in event cards

**Steps:**
1. Open frontend
2. Wait for completed event
3. Check event card in timeline

**Expected Result:**
- Thumbnail image displays on left side of event card
- Image loads without errors
- Shows actual frame from video (not emoji)

**Troubleshooting:**
- If thumbnail doesn't load, check browser console for 404 errors
- Verify file exists: `ls webrtc_streaming/clips/evt_*_thumb.jpg`
- Check file size is > 0 bytes

---

### Test 7: Multiple Concurrent Events ✓

**Objective:** Verify system handles multiple events

**Steps:**
1. Reduce detection interval in mock_detector (5-10 seconds)
2. Let system run for 2 minutes
3. Check for multiple clips created

**Expected Result:**
- Multiple MP4 files in `clips/` directory
- Each has unique event ID
- All videos are playable
- Database has entries for all events

**Verification:**
```bash
# Count clips
ls webrtc_streaming/clips/*.mp4 | wc -l

# Check database
sqlite3 webrtc_streaming/surveillance.db "SELECT event_id, status, duration FROM events;"
```

---

### Test 8: Pre-roll + Post-roll Timing ✓

**Objective:** Verify correct pre-roll and post-roll durations

**Steps:**
1. Start server
2. Wait for event
3. Check video duration

**Expected Result:**
- Video duration ≈ 7 seconds
- Contains 5 seconds pre-roll (before detection)
- Contains 2 seconds post-roll (after detection)

**Verification:**
```bash
# Get video duration
ffprobe -v error -show_entries format=duration \
  -of default=noprint_wrappers=1:nokey=1 \
  webrtc_streaming/clips/evt_*.mp4
# Should output: ~7.0 seconds
```

---

### Test 9: Memory Management ✓

**Objective:** Ensure no memory leaks

**Steps:**
1. Start server
2. Monitor memory usage
3. Let run for 10+ events
4. Check memory after events complete

**Expected Result:**
- Memory stays relatively constant after initial ramp-up
- No continuous increase in memory
- Ring buffer releases old frames

**Monitoring:**
```bash
# Linux/macOS
watch -n 1 'ps aux | grep python | grep server'

# Windows PowerShell
while($true) { 
  Get-Process python | Select-Object CPU,PM,WS,ProcessName 
  Start-Sleep 1 
}
```

**Expected Memory:**
- Initial: ~150-200 MB
- After stabilization: ~200-250 MB
- Should not exceed 500 MB for long-running operation

---

### Test 10: Error Handling ✓

**Objective:** Verify graceful error handling

**Test Cases:**

#### A. No Webcam Available
```bash
# Disconnect webcam or run on system without camera
python run_server.py
```
**Expected:**
- Warning: "⚠ Webcam not available..."
- Warning: "⚠ Frame capture disabled (no webcam)"
- Server continues running
- WebRTC endpoint returns appropriate error

#### B. Disk Full Simulation
```bash
# Create small partition or use disk quota
```
**Expected:**
- Error logged when write fails
- Event marked with error status
- System continues processing new events

#### C. Codec Not Available
**Expected:**
- Tries H.264 (avc1) first
- Falls back to MPEG4 (mp4v)
- Logs codec being used

---

## Performance Benchmarks

### Expected Performance

| Metric | Target | Notes |
|--------|--------|-------|
| Frame Capture Rate | 30 FPS | Should match webcam FPS |
| Video Write Speed | Real-time | No buffering lag |
| Thumbnail Generation | < 100ms | Per event |
| Memory Usage | < 300 MB | Stable after startup |
| CPU Usage | < 30% | On modern CPU |
| Event Processing | < 500ms | Detection to recording start |

### Monitoring Commands

```bash
# Check FPS (from logs)
grep "Frame capture" logs.txt | tail -20

# Monitor resource usage
htop  # Linux
top   # macOS
Task Manager  # Windows

# Check disk I/O
iostat 1  # Linux/macOS
```

---

## Troubleshooting

### Issue: "Module 'cv2' has no ... member" (Pylint Errors)

**Cause:** Pylint false positive (OpenCV uses dynamic loading)

**Solution:** These are warnings only. Code works correctly. To suppress:
```python
# pylint: disable=no-member
```

### Issue: Video file size is 0 bytes

**Cause:** VideoWriter failed to initialize

**Debug:**
1. Check codec availability:
   ```python
   import cv2
   print(cv2.getBuildInformation())
   ```
2. Try different codec in `video_recorder.py`
3. Check file permissions on `clips/` directory

### Issue: Frames not captured

**Cause:** Webcam not accessible or MediaRelay not subscribed

**Debug:**
1. Check webcam with:
   ```python
   import cv2
   cap = cv2.VideoCapture(0)
   ret, frame = cap.read()
   print(f"Webcam working: {ret}")
   ```
2. Check logs for "✓ Frame capture started"
3. Verify relay track exists

### Issue: Frontend video won't play

**Causes & Solutions:**

1. **Browser codec support:**
   - Try different browser (Chrome recommended)
   - Check browser console for errors

2. **File not found:**
   - Verify clip exists: `ls clips/`
   - Check file size > 0

3. **CORS issue:**
   - Check CORS headers in server.py
   - Clear browser cache

4. **Wrong file path:**
   - Verify database has correct `clip_path`
   - Check path construction in endpoints

---

## Configuration Options

Edit values in `backend/video_recorder.py`:

```python
class VideoRecorder:
    def __init__(
        self,
        fps: float = 30.0,           # Frame rate
        width: int = 640,             # Video width
        height: int = 480,            # Video height
    ):
```

Edit values in `backend/ring_buffer.py`:

```python
ring_buffer = RingBuffer(
    duration_seconds=5.0,  # Pre-roll duration
    fps=30.0               # Expected FPS
)
```

Edit values in `backend/event_manager.py`:

```python
event_manager = EventManager(
    preroll_seconds=5.0,      # Pre-roll
    postroll_seconds=2.0,     # Post-roll
    grace_period_seconds=3.5  # Grace before stop
)
```

---

## Success Criteria

All tests pass if:

✅ Webcam initializes successfully  
✅ Frame capture runs at 30 FPS  
✅ Ring buffer stores actual frame data  
✅ Video clips are created and playable  
✅ Thumbnails are generated correctly  
✅ Clips stream to frontend  
✅ Thumbnails display in timeline  
✅ Multiple events can be recorded  
✅ Memory usage is stable  
✅ Errors are handled gracefully  

---

## Next Steps

After successful testing:

1. **Optimize codec settings** for file size vs. quality
2. **Add audio support** if needed
3. **Implement cloud storage** for clips
4. **Add video compression** post-processing
5. **Implement HLS streaming** for better browser compatibility
6. **Add configurable resolution** per camera

---

## Support

If you encounter issues:

1. Check logs in terminal
2. Review browser console (F12)
3. Verify file permissions on `clips/` directory
4. Check disk space
5. Verify OpenCV installation
6. Test webcam with external tools

For detailed debugging, enable verbose logging:

```python
logging.basicConfig(level=logging.DEBUG)
```

