# Multi-stage Dockerfile for Insurance Chatbot
# Stage 1: Builder - Install dependencies
FROM python:3.11-slim as builder

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --user -r requirements.txt

# Stage 2: Runtime - Lean production image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Create non-root user for security
RUN useradd -m -u 1000 chatbot && \
    chown -R chatbot:chatbot /app

# Copy Python packages from builder
COPY --from=builder --chown=chatbot:chatbot /root/.local /home/chatbot/.local

# Copy application code
COPY --chown=chatbot:chatbot . .

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH=/home/chatbot/.local/bin:$PATH \
    PORT=8000

# Switch to non-root user
USER chatbot

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/cache/stats', timeout=5)"

# Run the application with gunicorn for production
CMD ["sh", "-c", "gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:api --bind 0.0.0.0:${PORT} --timeout 120 --access-logfile - --error-logfile -"]
