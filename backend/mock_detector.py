"""
Mock YOLO Detector - Simulates tracker.py ObjectTracker behavior
Generates random detections for testing without actual YOLO model
"""

import random
import time
from typing import Dict, List, Tuple
import asyncio


class MockDetector:
    """Mock YOLO detector that generates random detections"""
    
    # Animal classes from COCO dataset (matching tracker.py)
    ANIMAL_CLASSES = {
        14: "bird",
        15: "cat",
        16: "dog",
        17: "horse",
        18: "sheep",
        19: "cow",
        20: "elephant",
        21: "bear",
        22: "zebra",
        23: "giraffe"
    }
    
    # Additional wildlife classes for variety
    EXTENDED_CLASSES = {
        **ANIMAL_CLASSES,
        24: "deer",
        25: "fox",
        26: "wolf",
        27: "raccoon",
        28: "squirrel"
    }
    
    def __init__(self, detection_interval: Tuple[int, int] = (5, 10), frame_width: int = 640, frame_height: int = 480):
        """
        Initialize mock detector
        
        Args:
            detection_interval: Tuple of (min_seconds, max_seconds) between detections
            frame_width: Frame width for bbox generation
            frame_height: Frame height for bbox generation
        """
        self.detection_interval = detection_interval
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.active_tracks = {}  # track_id -> {class_id, class_name, bbox, confidence, ttl}
        self.next_track_id = 1
        self.frame_count = 0
        self.fps = 30.0
        self.last_detection_time = time.time()
        self.is_running = False
        
    def _generate_bbox(self) -> List[float]:
        """Generate a random bounding box [x1, y1, x2, y2]"""
        # Box size between 10% and 40% of frame dimensions
        width = random.randint(int(self.frame_width * 0.1), int(self.frame_width * 0.4))
        height = random.randint(int(self.frame_height * 0.1), int(self.frame_height * 0.4))
        
        # Random position ensuring box stays within frame
        x1 = random.randint(0, self.frame_width - width)
        y1 = random.randint(0, self.frame_height - height)
        x2 = x1 + width
        y2 = y1 + height
        
        return [round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2)]
    
    def _create_detection(self, class_id: int, class_name: str, track_id: int = None) -> Dict:
        """Create a detection dict matching tracker.py format"""
        return {
            "track_id": track_id,
            "class_id": class_id,
            "class_name": class_name,
            "confidence": round(random.uniform(0.75, 0.95), 3),
            "bbox": self._generate_bbox()
        }
    
    def _should_trigger_detection(self) -> bool:
        """Determine if a new detection should be triggered"""
        current_time = time.time()
        elapsed = current_time - self.last_detection_time
        threshold = random.uniform(*self.detection_interval)
        return elapsed >= threshold
    
    def _update_active_tracks(self):
        """Update existing tracks, remove expired ones"""
        expired_tracks = []
        
        for track_id, track_info in self.active_tracks.items():
            track_info['ttl'] -= 1
            if track_info['ttl'] <= 0:
                expired_tracks.append(track_id)
            else:
                # Slightly move the bounding box to simulate motion
                bbox = track_info['bbox']
                dx = random.randint(-10, 10)
                dy = random.randint(-10, 10)
                bbox[0] = max(0, min(self.frame_width - (bbox[2] - bbox[0]), bbox[0] + dx))
                bbox[1] = max(0, min(self.frame_height - (bbox[3] - bbox[1]), bbox[1] + dy))
                bbox[2] = bbox[0] + (bbox[2] - bbox[0])
                bbox[3] = bbox[1] + (bbox[3] - bbox[1])
        
        # Remove expired tracks
        for track_id in expired_tracks:
            del self.active_tracks[track_id]
    
    def process_frame(self) -> Tuple[Dict, bool]:
        """
        Process a frame and return detection metadata
        
        Returns:
            Tuple of (metadata, has_new_detection)
        """
        self.frame_count += 1
        has_new_detection = False
        
        # Update existing tracks
        self._update_active_tracks()
        
        # Check if we should trigger a new detection
        if self._should_trigger_detection() and len(self.active_tracks) == 0:
            # Create 1-3 new detections
            num_detections = random.randint(1, 3)
            
            for _ in range(num_detections):
                # Pick a random animal class
                class_id = random.choice(list(self.EXTENDED_CLASSES.keys()))
                class_name = self.EXTENDED_CLASSES[class_id]
                
                # Create new track
                track_id = self.next_track_id
                self.next_track_id += 1
                
                # Track will persist for 60-150 frames (2-5 seconds at 30fps)
                ttl = random.randint(60, 150)
                
                self.active_tracks[track_id] = {
                    'class_id': class_id,
                    'class_name': class_name,
                    'bbox': self._generate_bbox(),
                    'confidence': round(random.uniform(0.75, 0.95), 3),
                    'ttl': ttl
                }
            
            self.last_detection_time = time.time()
            has_new_detection = True
        
        # Build detections list from active tracks
        detections = []
        detected_classes = set()
        
        for track_id, track_info in self.active_tracks.items():
            detections.append({
                "track_id": track_id,
                "class_id": track_info['class_id'],
                "class_name": track_info['class_name'],
                "confidence": track_info['confidence'],
                "bbox": track_info['bbox'].copy()
            })
            detected_classes.add(track_info['class_name'])
        
        # Build metadata matching tracker.py format
        metadata = {
            "num_detections": len(detections),
            "detections": detections,
            "detected_classes": list(sorted(detected_classes)),
            "fps": round(self.fps, 1),
            "frame_count": self.frame_count
        }
        
        return metadata, has_new_detection
    
    async def start_detection_loop(self, callback):
        """
        Start continuous detection loop
        
        Args:
            callback: Async function to call when new detection occurs
        """
        self.is_running = True
        print("✓ Mock detector started")
        
        while self.is_running:
            metadata, has_new_detection = self.process_frame()
            
            if has_new_detection and callback:
                await callback(metadata)
            
            # Simulate 30 FPS (33ms per frame)
            await asyncio.sleep(0.033)
    
    def stop(self):
        """Stop detection loop"""
        self.is_running = False
        print("✓ Mock detector stopped")
    
    def get_fps(self) -> float:
        """Get current FPS"""
        return self.fps
    
    def reset_stats(self):
        """Reset frame count and timing stats"""
        self.frame_count = 0
        self.active_tracks.clear()
        self.next_track_id = 1

