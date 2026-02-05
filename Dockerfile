# AI Surveillance System - Dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    # Video/media processing
    ffmpeg \
    libavdevice-dev \
    libavfilter-dev \
    libopus-dev \
    libvpx-dev \
    libsrtp2-dev \
    # OpenCV dependencies
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libgstreamer1.0-0 \
    libgstreamer-plugins-base1.0-0 \
    # V4L2 for camera access
    v4l-utils \
    # Cleanup
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements_webrtc.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements_webrtc.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p clips

# Expose port
EXPOSE 8000

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/api/stats')" || exit 1

# Run the application
CMD ["python", "run_server.py"]

