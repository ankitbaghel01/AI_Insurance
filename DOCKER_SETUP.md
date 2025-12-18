# Docker Setup Guide - Insurance Chatbot

## Overview

This guide explains how to run the Insurance Chatbot using Docker and Docker Compose.

## Prerequisites

- Docker Desktop installed ([Download](https://www.docker.com/products/docker-desktop))
- Docker Compose (included with Docker Desktop)
- Git (optional, for cloning)

## Quick Start

### 1. Setup Environment Variables

Create a `.env` file from the example:

```bash
# Copy example file
cp .env.example .env

# Edit .env file and add your credentials
# Required:
# - GOOGLE_API_KEY
# - SMTP credentials (for OTP)
```

**Example `.env` file:**
```env
GOOGLE_API_KEY=AIzaSyB...your_key_here
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
SMTP_FROM=your_email@gmail.com
```

### 2. Start the Application

```bash
# Start all services (chatbot + Redis)
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f chatbot
```

### 3. Test the Application

```bash
# Check health
curl http://localhost:8000/cache/stats

# Send a test message
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "thread_id": "test-123",
    "message": "I want bike insurance"
  }'
```

### 4. Stop the Application

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (clears cache)
docker-compose down -v
```

---

## Detailed Setup

### Building the Docker Image

#### Option 1: Using Docker Compose (Recommended)

```bash
# Build and start
docker-compose up --build -d

# Rebuild only
docker-compose build

# Force rebuild (no cache)
docker-compose build --no-cache
```

#### Option 2: Using Docker Directly

```bash
# Build the image
docker build -t insurance-chatbot:latest .

# Run the container
docker run -d \
  --name chatbot \
  -p 8000:8000 \
  --env-file .env \
  insurance-chatbot:latest

# View logs
docker logs -f chatbot

# Stop and remove
docker stop chatbot
docker rm chatbot
```

---

## Architecture

### Services

**1. Chatbot (Main Application)**
- Port: 8000
- Framework: FastAPI
- Workers: 4 (Gunicorn)
- Health check: `/cache/stats`

**2. Redis (Cache & State)**
- Port: 6379
- Memory: 256MB
- Eviction policy: LRU (Least Recently Used)
- Persistence: Enabled (appendonly)

**3. PostgreSQL (Optional)**
- Port: 5432
- Database: chatbot
- User: chatbot_user

### Network

All services run on a custom bridge network: `chatbot-network`

### Volumes

- `redis_data`: Persists Redis data
- `./logs`: Application logs (mounted from host)

---

## Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GOOGLE_API_KEY` | Yes | - | Google Gemini API key |
| `SMTP_HOST` | Yes | smtp.gmail.com | SMTP server |
| `SMTP_PORT` | Yes | 587 | SMTP port |
| `SMTP_USER` | Yes | - | Email username |
| `SMTP_PASSWORD` | Yes | - | Email password |
| `SMTP_FROM` | Yes | - | From email address |
| `REDIS_URL` | No | redis://redis:6379 | Redis connection URL |
| `PORT` | No | 8000 | Application port |

### Health Checks

**Chatbot Service:**
```yaml
healthcheck:
  test: GET /cache/stats
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 40s
```

**Redis Service:**
```yaml
healthcheck:
  test: redis-cli ping
  interval: 10s
  timeout: 5s
  retries: 5
```

---

## Production Deployment

### Using Docker Swarm

```bash
# Initialize swarm
docker swarm init

# Deploy stack
docker stack deploy -c docker-compose.yml chatbot

# Check services
docker stack services chatbot

# View logs
docker service logs chatbot_chatbot

# Remove stack
docker stack rm chatbot
```

### Using Kubernetes

Convert docker-compose to Kubernetes:

```bash
# Install kompose
curl -L https://github.com/kubernetes/kompose/releases/download/v1.31.2/kompose-linux-amd64 -o kompose
chmod +x kompose
sudo mv kompose /usr/local/bin/

# Convert
kompose convert -f docker-compose.yml

# Deploy
kubectl apply -f .

# Check status
kubectl get pods
kubectl get services
```

---

## Monitoring & Logging

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f chatbot
docker-compose logs -f redis

# Last 100 lines
docker-compose logs --tail=100 chatbot

# Since specific time
docker-compose logs --since 2024-01-01T00:00:00 chatbot
```

### Access Container Shell

```bash
# Chatbot container
docker-compose exec chatbot /bin/sh

# Redis CLI
docker-compose exec redis redis-cli

# Run Python commands
docker-compose exec chatbot python -c "print('Hello')"
```

### Monitor Resources

```bash
# Resource usage
docker stats

# Specific container
docker stats chatbot-redis
```

---

## Troubleshooting

### Issue: Container won't start

**Check logs:**
```bash
docker-compose logs chatbot
```

**Common causes:**
1. Missing `.env` file → Create from `.env.example`
2. Invalid API key → Check `GOOGLE_API_KEY`
3. Port already in use → Change port in `docker-compose.yml`

### Issue: Redis connection failed

**Check Redis status:**
```bash
docker-compose exec redis redis-cli ping
# Should return: PONG
```

**Restart Redis:**
```bash
docker-compose restart redis
```

### Issue: Out of memory

**Check memory usage:**
```bash
docker stats chatbot-redis
```

**Increase Redis memory:**
```yaml
# In docker-compose.yml
command: redis-server --maxmemory 512mb
```

### Issue: Slow performance

**Check worker count:**
```dockerfile
# In Dockerfile, increase workers
CMD ["gunicorn", "-w", "8", ...]  # Increase from 4 to 8
```

**Check logs for bottlenecks:**
```bash
docker-compose logs -f chatbot | grep "took"
```

---

## Advanced Configuration

### Custom Dockerfile

For development with live reload:

```dockerfile
# Dockerfile.dev
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Use uvicorn with reload for development
CMD ["uvicorn", "main:api", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

**Run with:**
```bash
docker build -f Dockerfile.dev -t chatbot:dev .
docker run -p 8000:8000 -v $(pwd):/app chatbot:dev
```

### Multi-Architecture Build

Build for ARM64 (M1 Mac) and AMD64:

```bash
# Create builder
docker buildx create --name multiarch --use

# Build for multiple platforms
docker buildx build \
  --platform linux/amd64,linux/arm64 \
  -t your-registry/chatbot:latest \
  --push \
  .
```

### Using Docker Secrets (Production)

```bash
# Create secrets
echo "your_api_key" | docker secret create google_api_key -
echo "your_smtp_password" | docker secret create smtp_password -

# Update docker-compose.yml
secrets:
  google_api_key:
    external: true
  smtp_password:
    external: true

services:
  chatbot:
    secrets:
      - google_api_key
      - smtp_password
```

---

## Performance Tuning

### Optimize Image Size

Current image size: ~300MB

**Reduce size:**
1. Use `python:3.11-alpine` instead of `slim`
2. Remove unnecessary dependencies
3. Use multi-stage build (already implemented)

```dockerfile
FROM python:3.11-alpine

# Install only runtime dependencies
RUN apk add --no-cache libpq

# Copy only necessary files
COPY --from=builder /root/.local /root/.local
COPY main.py chatbot.py otp_utils.py ./
```

### Optimize Startup Time

**Current startup:** ~10s
**Target:** <5s

**Optimizations:**
1. Pre-compile Python files
2. Reduce dependencies
3. Use gunicorn preload

```dockerfile
# Add to Dockerfile
RUN python -m compileall .

CMD ["gunicorn", "-w", "4", "--preload", ...]
```

### Resource Limits

```yaml
# docker-compose.yml
services:
  chatbot:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 1G
        reservations:
          cpus: '0.5'
          memory: 512M
```

---

## Backup & Restore

### Backup Redis Data

```bash
# Create backup
docker-compose exec redis redis-cli SAVE
docker cp chatbot-redis:/data/dump.rdb ./backup/redis-$(date +%Y%m%d).rdb

# Scheduled backup (cron)
0 2 * * * docker-compose exec redis redis-cli SAVE && docker cp chatbot-redis:/data/dump.rdb /backups/redis-$(date +\%Y\%m\%d).rdb
```

### Restore Redis Data

```bash
# Stop Redis
docker-compose stop redis

# Copy backup
docker cp ./backup/redis-20240115.rdb chatbot-redis:/data/dump.rdb

# Start Redis
docker-compose start redis
```

---

## CI/CD Integration

### GitHub Actions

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
      - uses: actions/checkout@v3

      - name: Build Docker image
        run: docker build -t chatbot:${{ github.sha }} .

      - name: Run tests
        run: |
          docker run chatbot:${{ github.sha }} pytest

      - name: Push to registry
        run: |
          docker tag chatbot:${{ github.sha }} your-registry/chatbot:latest
          docker push your-registry/chatbot:latest
```

---

## Security Best Practices

1. **Use non-root user** ✅ (Already implemented)
2. **Scan for vulnerabilities:**
   ```bash
   docker scan insurance-chatbot:latest
   ```

3. **Use secrets for sensitive data:**
   - Never commit `.env` file
   - Use Docker secrets or environment variables
   - Rotate API keys regularly

4. **Update base images regularly:**
   ```bash
   docker pull python:3.11-slim
   docker-compose build --no-cache
   ```

5. **Limit container capabilities:**
   ```yaml
   security_opt:
     - no-new-privileges:true
   cap_drop:
     - ALL
   ```

---

## Quick Reference

### Common Commands

```bash
# Start
docker-compose up -d

# Stop
docker-compose down

# Restart
docker-compose restart

# Rebuild
docker-compose up --build -d

# View logs
docker-compose logs -f

# Check status
docker-compose ps

# Execute command
docker-compose exec chatbot python -c "print('test')"

# Shell access
docker-compose exec chatbot /bin/sh

# Clean up
docker-compose down -v --remove-orphans
docker system prune -a
```

### Useful Scripts

**Start script** (`start.sh`):
```bash
#!/bin/bash
echo "Starting Insurance Chatbot..."
docker-compose up -d
echo "Waiting for services..."
sleep 10
echo "Testing connection..."
curl -s http://localhost:8000/cache/stats | jq
echo "Chatbot is ready!"
```

**Backup script** (`backup.sh`):
```bash
#!/bin/bash
BACKUP_DIR="./backups/$(date +%Y%m%d_%H%M%S)"
mkdir -p $BACKUP_DIR
docker-compose exec redis redis-cli SAVE
docker cp chatbot-redis:/data/dump.rdb $BACKUP_DIR/
echo "Backup saved to $BACKUP_DIR"
```

---

## Support

For issues or questions:
1. Check logs: `docker-compose logs -f`
2. Verify environment variables in `.env`
3. Check Docker documentation
4. Review error messages in application logs

---

**Your Docker setup is now complete!** 🐳

Run `docker-compose up -d` to start the chatbot.
