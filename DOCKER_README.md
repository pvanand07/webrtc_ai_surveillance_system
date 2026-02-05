# Docker Deployment Guide

This guide covers deploying the AI Surveillance System using Docker and Docker Compose.

## Prerequisites

- Docker Engine 20.10+
- Docker Compose 1.29+
- Webcam/camera device accessible to Docker

## Quick Start

### 1. Basic Deployment

```bash
cd webrtc_streaming

# Build and start the container
docker-compose up -d

# View logs
docker-compose logs -f

# Access the application
# Open browser: http://localhost:8000
```

### 2. Development Mode

For development with hot reload:

```bash
# Use development compose file
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up

# Code changes will auto-reload the server
```

### 3. Production Deployment

```bash
# Use production configuration
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f surveillance
```

## Configuration

### Environment Variables

Configure the system via environment variables in `docker-compose.yml`:

```yaml
environment:
  - VIDEO_WIDTH=640          # Video resolution width
  - VIDEO_HEIGHT=480         # Video resolution height
  - VIDEO_FPS=30             # Frames per second
  - PREROLL_SECONDS=5        # Pre-roll duration
  - POSTROLL_SECONDS=2       # Post-roll duration
  - LOG_LEVEL=INFO           # Logging level (DEBUG, INFO, WARNING, ERROR)
```

### Camera Device

By default, Docker Compose maps `/dev/video0` to the container. If your camera is on a different device:

```yaml
devices:
  - /dev/video1:/dev/video0  # Map host video1 to container video0
```

**Windows:** Camera passthrough requires WSL2 with USB/IP or Docker Desktop with device support.

**macOS:** Camera passthrough is limited. Consider running natively or using remote camera stream.

### Volumes

Three volumes are configured:

1. **clips/** - Stores recorded video clips
2. **surveillance.db** - SQLite database
3. **source code** (dev only) - For hot reload

```yaml
volumes:
  - ./clips:/app/clips                    # Video clips
  - ./surveillance.db:/app/surveillance.db # Database
  - ./backend:/app/backend                 # Code (dev)
  - ./frontend:/app/frontend               # Code (dev)
```

## Commands

### Container Management

```bash
# Start services
docker-compose up -d

# Stop services
docker-compose down

# Restart services
docker-compose restart

# View status
docker-compose ps

# Remove everything (including volumes)
docker-compose down -v
```

### Logs and Debugging

```bash
# View logs
docker-compose logs -f

# View logs for specific service
docker-compose logs -f surveillance

# Last 100 lines
docker-compose logs --tail=100 surveillance

# Execute command in running container
docker-compose exec surveillance bash

# Run Python shell
docker-compose exec surveillance python
```

### Building

```bash
# Build image
docker-compose build

# Build without cache
docker-compose build --no-cache

# Pull latest base images
docker-compose pull

# Build and start
docker-compose up --build -d
```

## Troubleshooting

### Issue: Cannot access webcam

**Error:** `Failed to open video device`

**Solutions:**

1. **Check device exists:**
   ```bash
   ls -l /dev/video*
   ```

2. **Check permissions:**
   ```bash
   # Add user to video group
   sudo usermod -aG video $USER
   
   # Or run with privileged mode (not recommended for production)
   # Add to docker-compose.yml:
   privileged: true
   ```

3. **Verify device in container:**
   ```bash
   docker-compose exec surveillance ls -l /dev/video0
   ```

### Issue: Port 8000 already in use

**Error:** `Bind for 0.0.0.0:8000 failed: port is already allocated`

**Solutions:**

1. **Change port mapping in docker-compose.yml:**
   ```yaml
   ports:
     - "8080:8000"  # Use host port 8080
   ```

2. **Stop conflicting service:**
   ```bash
   # Find process using port
   lsof -i :8000
   # or
   netstat -tuln | grep 8000
   ```

### Issue: Out of memory

**Error:** Container crashes or OOM killed

**Solutions:**

1. **Increase Docker memory limit:**
   - Docker Desktop: Settings → Resources → Memory

2. **Add memory limits to compose:**
   ```yaml
   deploy:
     resources:
       limits:
         memory: 2G
   ```

3. **Reduce ring buffer size:**
   Edit `backend/ring_buffer.py`:
   ```python
   ring_buffer = RingBuffer(duration_seconds=3.0, fps=30.0)
   ```

### Issue: Video codec not supported

**Error:** `Failed to initialize video writer`

**Solution:** Install additional codecs:

```dockerfile
# Add to Dockerfile
RUN apt-get update && apt-get install -y \
    libx264-dev \
    libx265-dev \
    && rm -rf /var/lib/apt/lists/*
```

### Issue: Database locked

**Error:** `sqlite3.OperationalError: database is locked`

**Solutions:**

1. **Don't share database between multiple containers**
2. **Use PostgreSQL for production** (see Advanced section)
3. **Ensure only one instance running:**
   ```bash
   docker-compose down
   docker-compose up -d
   ```

## Advanced Configuration

### Using PostgreSQL Instead of SQLite

For production with multiple containers:

1. **Add PostgreSQL to docker-compose.yml:**
   ```yaml
   postgres:
     image: postgres:15
     environment:
       POSTGRES_DB: surveillance
       POSTGRES_USER: surveillance
       POSTGRES_PASSWORD: changeme
     volumes:
       - postgres_data:/var/lib/postgresql/data
   
   volumes:
     postgres_data:
   ```

2. **Update surveillance service:**
   ```yaml
   surveillance:
     environment:
       - DATABASE_URL=postgresql://surveillance:changeme@postgres:5432/surveillance
     depends_on:
       - postgres
   ```

3. **Modify database.py:**
   ```python
   # Use environment variable
   DATABASE_URL = os.getenv(
       "DATABASE_URL",
       f"sqlite:///{BASE_DIR / 'surveillance.db'}"
   )
   ```

### Adding Cloud Storage for Clips

Mount S3/cloud storage for clips:

```yaml
surveillance:
  environment:
    - AWS_ACCESS_KEY_ID=your_key
    - AWS_SECRET_ACCESS_KEY=your_secret
    - S3_BUCKET=surveillance-clips
    - S3_REGION=us-east-1
```

### Multi-Camera Setup

Deploy multiple containers for multiple cameras:

```yaml
surveillance-camera1:
  extends: surveillance
  container_name: surveillance_cam1
  ports:
    - "8001:8000"
  devices:
    - /dev/video0:/dev/video0
  environment:
    - CAMERA_ID=camera-1

surveillance-camera2:
  extends: surveillance
  container_name: surveillance_cam2
  ports:
    - "8002:8000"
  devices:
    - /dev/video1:/dev/video0
  environment:
    - CAMERA_ID=camera-2
```

### Adding Nginx Reverse Proxy

Create `nginx.conf`:

```nginx
events {
    worker_connections 1024;
}

http {
    upstream surveillance {
        server surveillance:8000;
    }

    server {
        listen 80;
        server_name surveillance.example.com;

        location / {
            proxy_pass http://surveillance;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }

        # WebSocket support
        location /ws/ {
            proxy_pass http://surveillance;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
        }

        # Increase timeouts for video streaming
        location /api/events/ {
            proxy_pass http://surveillance;
            proxy_buffering off;
            proxy_request_buffering off;
            client_max_body_size 100M;
        }
    }
}
```

## Performance Tuning

### Optimize Docker Build

Use multi-stage build for smaller images:

```dockerfile
# Build stage
FROM python:3.11-slim as builder
WORKDIR /app
COPY requirements_webrtc.txt .
RUN pip install --user -r requirements_webrtc.txt

# Runtime stage
FROM python:3.11-slim
WORKDIR /app
COPY --from=builder /root/.local /root/.local
COPY . .
ENV PATH=/root/.local/bin:$PATH
CMD ["python", "run_server.py"]
```

### Resource Limits

Set appropriate limits:

```yaml
deploy:
  resources:
    limits:
      cpus: '2.0'        # 2 CPU cores max
      memory: 2G         # 2GB RAM max
    reservations:
      cpus: '0.5'        # 0.5 CPU cores minimum
      memory: 512M       # 512MB RAM minimum
```

### Network Optimization

Use host network for better performance (less secure):

```yaml
surveillance:
  network_mode: "host"
  # Remove ports mapping (not needed with host mode)
```

## Monitoring

### Health Checks

The container includes a health check:

```bash
# Check health status
docker inspect --format='{{.State.Health.Status}}' ai_surveillance

# View health check logs
docker inspect --format='{{range .State.Health.Log}}{{.Output}}{{end}}' ai_surveillance
```

### Metrics

Monitor container metrics:

```bash
# Resource usage
docker stats ai_surveillance

# Continuous monitoring
docker stats --no-stream
```

### Logs

Configure log rotation:

```yaml
logging:
  driver: "json-file"
  options:
    max-size: "10m"      # Max log file size
    max-file: "3"        # Number of log files to keep
```

## Backup and Restore

### Backup

```bash
# Backup clips
tar -czf clips_backup.tar.gz clips/

# Backup database
sqlite3 surveillance.db ".backup surveillance_backup.db"

# Or use Docker volumes
docker run --rm -v webrtc_streaming_clips:/data -v $(pwd):/backup \
  alpine tar -czf /backup/clips_backup.tar.gz /data
```

### Restore

```bash
# Restore clips
tar -xzf clips_backup.tar.gz

# Restore database
cp surveillance_backup.db surveillance.db

# Restart container
docker-compose restart
```

## Security Considerations

### 1. Don't Run as Root

Add to Dockerfile:

```dockerfile
RUN useradd -m -u 1000 surveillance
USER surveillance
```

### 2. Use Secrets for Sensitive Data

```yaml
secrets:
  db_password:
    file: ./secrets/db_password.txt

services:
  surveillance:
    secrets:
      - db_password
```

### 3. Enable SSL/TLS

Use Let's Encrypt with Nginx:

```bash
# Install certbot
docker-compose exec nginx apk add certbot

# Generate certificate
certbot certonly --webroot -w /var/www/html -d surveillance.example.com
```

### 4. Limit Capabilities

```yaml
surveillance:
  cap_drop:
    - ALL
  cap_add:
    - NET_BIND_SERVICE
    - DAC_READ_SEARCH
```

## CI/CD Integration

### GitHub Actions Example

```yaml
# .github/workflows/docker.yml
name: Docker Build and Push

on:
  push:
    branches: [main]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Build Docker image
        run: |
          cd webrtc_streaming
          docker build -t surveillance:latest .
      
      - name: Push to registry
        run: |
          docker tag surveillance:latest registry.example.com/surveillance:latest
          docker push registry.example.com/surveillance:latest
```

## Support

For issues:

1. Check logs: `docker-compose logs -f`
2. Verify configuration: `docker-compose config`
3. Test camera: `docker-compose exec surveillance python -c "import cv2; print(cv2.VideoCapture(0).read())"`
4. Check health: `docker inspect ai_surveillance`

## References

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)
- [OpenCV with Docker](https://docs.opencv.org/master/d2/de6/tutorial_py_setup_in_ubuntu.html)

