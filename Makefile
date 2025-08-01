# Makefile for RAG Pipeline

.PHONY: help install install-dev test test-unit test-integration lint format clean docker-build docker-up docker-down migrate setup

# Default target
help:
	@echo "Available commands:"
	@echo "  install       Install production dependencies"
	@echo "  install-dev   Install development dependencies"
	@echo "  test          Run all tests"
	@echo "  test-unit     Run unit tests only"
	@echo "  test-integration Run integration tests only"
	@echo "  lint          Run linting checks"
	@echo "  format        Format code with black and isort"
	@echo "  clean         Clean up temporary files"
	@echo "  docker-build  Build Docker images"
	@echo "  docker-up     Start services with Docker Compose"
	@echo "  docker-down   Stop Docker services"
	@echo "  migrate       Run database migrations"
	@echo "  setup         Complete setup for development"

# Installation
install:
	pip install -r requirements.txt

install-dev:
	pip install -r requirements-dev.txt
	pre-commit install

# Testing
test:
	pytest --cov=app --cov-report=html --cov-report=term-missing

test-unit:
	pytest tests/unit/ -v

test-integration:
	pytest tests/integration/ -v

test-watch:
	pytest-watch -- --cov=app

# Code quality
lint:
	flake8 app/ tests/
	mypy app/
	black --check app/ tests/
	isort --check-only app/ tests/

format:
	black app/ tests/
	isort app/ tests/

# Cleanup
clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .coverage htmlcov/ .pytest_cache/
	rm -rf uploads/ vector_store/ logs/
	rm -f test.db

# Docker operations
docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

docker-restart:
	docker-compose restart

# Database operations
migrate:
	alembic upgrade head

migrate-create:
	alembic revision --autogenerate -m "$(MSG)"

migrate-downgrade:
	alembic downgrade -1

# Development setup
setup: install-dev migrate
	mkdir -p uploads logs vector_store
	@echo "Setup complete! Run 'make docker-up' to start services."

# Production deployment
deploy-prod:
	docker-compose -f docker-compose.prod.yml up -d --build

# Monitoring
logs:
	tail -f logs/app.log

health-check:
	curl -f http://localhost:8000/health || exit 1

# Load testing
load-test:
	locust -f tests/load/locustfile.py --host=http://localhost:8000

# Documentation
docs-serve:
	mkdocs serve

docs-build:
	mkdocs build

# Security scanning
security-scan:
	bandit -r app/
	safety check

# Performance profiling
profile:
	py-spy record -o profile.svg -- python -m uvicorn app.main:app

# Database backup (for production)
backup-db:
	pg_dump $(DATABASE_URL) > backup_$(shell date +%Y%m%d_%H%M%S).sql

# Environment management
env-example:
	@echo "Creating .env.example from current .env"
	@sed 's/=.*/=/' .env > .env.example

# Quick development commands
dev: docker-up
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-worker:
	celery -A app.celery_app worker --loglevel=info --reload

dev-beat:
	celery -A app.celery_app beat --loglevel=info

# Testing with different environments
test-sqlite:
	DATABASE_URL=sqlite:///test.db pytest

test-postgres:
	docker-compose up -d postgres
	sleep 5
	DATABASE_URL=postgresql://raguser:ragpassword@localhost:5432/ragdb pytest
	docker-compose stop postgres