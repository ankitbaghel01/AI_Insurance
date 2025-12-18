# Makefile for Insurance Chatbot

.PHONY: help build up down restart logs shell test clean install backup

# Default target
help:
	@echo "Insurance Chatbot - Available Commands:"
	@echo ""
	@echo "  make install      - Install dependencies locally"
	@echo "  make run          - Run locally without Docker"
	@echo ""
	@echo "  make build        - Build Docker images"
	@echo "  make up           - Start all services"
	@echo "  make down         - Stop all services"
	@echo "  make restart      - Restart all services"
	@echo "  make logs         - View logs (all services)"
	@echo "  make logs-app     - View application logs only"
	@echo "  make logs-redis   - View Redis logs only"
	@echo ""
	@echo "  make shell        - Access application shell"
	@echo "  make redis-cli    - Access Redis CLI"
	@echo "  make test         - Run tests"
	@echo "  make ps           - Show running containers"
	@echo "  make stats        - Show container resource usage"
	@echo ""
	@echo "  make backup       - Backup Redis data"
	@echo "  make clean        - Stop and remove all containers, volumes"
	@echo "  make prune        - Remove unused Docker resources"
	@echo ""

# Local development
install:
	@echo "Installing dependencies..."
	pip install -r requirements.txt

run:
	@echo "Starting application locally..."
	uvicorn main:api --reload --host 0.0.0.0 --port 8000

# Docker commands
build:
	@echo "Building Docker images..."
	docker-compose build

up:
	@echo "Starting all services..."
	docker-compose up -d
	@echo "Waiting for services to be ready..."
	@sleep 5
	@echo "Services started! Access at http://localhost:8000"

down:
	@echo "Stopping all services..."
	docker-compose down

restart:
	@echo "Restarting all services..."
	docker-compose restart

logs:
	docker-compose logs -f

logs-app:
	docker-compose logs -f chatbot

logs-redis:
	docker-compose logs -f redis

# Container access
shell:
	@echo "Accessing application shell..."
	docker-compose exec chatbot /bin/sh

redis-cli:
	@echo "Accessing Redis CLI..."
	docker-compose exec redis redis-cli

# Testing
test:
	@echo "Running tests..."
	docker-compose exec chatbot pytest -v

test-local:
	@echo "Running tests locally..."
	pytest -v

# Monitoring
ps:
	docker-compose ps

stats:
	docker stats

health:
	@echo "Checking application health..."
	@curl -s http://localhost:8000/cache/stats | python -m json.tool || echo "Service not available"

# Maintenance
backup:
	@echo "Creating backup..."
	@mkdir -p backups
	@docker-compose exec redis redis-cli SAVE
	@docker cp chatbot-redis:/data/dump.rdb backups/redis-backup-$$(date +%Y%m%d_%H%M%S).rdb
	@echo "Backup created in backups/ directory"

clean:
	@echo "Cleaning up containers and volumes..."
	docker-compose down -v
	@echo "Cleanup complete"

prune:
	@echo "Removing unused Docker resources..."
	docker system prune -a -f
	@echo "Prune complete"

# Development workflow
dev: down build up logs

# Production deployment
deploy:
	@echo "Deploying to production..."
	docker-compose -f docker-compose.yml up -d --build
	@echo "Deployment complete"

# Cache management
cache-stats:
	@echo "Cache statistics:"
	@curl -s http://localhost:8000/cache/stats | python -m json.tool

cache-clear:
	@echo "Clearing cache..."
	@curl -s -X DELETE http://localhost:8000/cache/clear | python -m json.tool

# Database operations (if using PostgreSQL)
db-shell:
	docker-compose exec postgres psql -U chatbot_user -d chatbot

db-backup:
	@echo "Backing up database..."
	@mkdir -p backups
	@docker-compose exec postgres pg_dump -U chatbot_user chatbot > backups/db-backup-$$(date +%Y%m%d_%H%M%S).sql
	@echo "Database backup created"

# Environment setup
init:
	@echo "Initializing project..."
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo ".env file created. Please update with your credentials."; \
	else \
		echo ".env file already exists."; \
	fi
	@echo "Initialization complete"

# Quick test endpoint
quick-test:
	@echo "Testing chat endpoint..."
	@curl -X POST "http://localhost:8000/chat" \
		-H "Content-Type: application/json" \
		-d '{"thread_id": "test-123", "message": "Hello"}' | python -m json.tool
