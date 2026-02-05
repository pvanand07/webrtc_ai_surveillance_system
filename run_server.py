"""
Entry point for running the AI Surveillance System server
"""

import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

if __name__ == "__main__":
    import uvicorn
    from backend.server import app
    
    print("=" * 70)
    print("🎥 AI SURVEILLANCE SYSTEM")
    print("=" * 70)
    print("Starting server on http://localhost:8000")
    print("Press CTRL+C to stop")
    print("=" * 70)
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")

