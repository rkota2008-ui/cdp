# Makefile for CDP application

.PHONY: install dev test lint format run docker-up docker-down clean

# Install production dependencies
install:
	pip install -e .

# Install development dependencies
dev:
	pip install -e ".[dev]"

# Run tests
test:
	pytest tests/ -v --cov=src --cov-report=html

# Run linters
lint:
	ruff check src/ tests/
	mypy src/

# Format code
format:
	black src/ tests/
	ruff check --fix src/ tests/

# Run the API server
run:
	uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# Run Celery worker
worker:
	celery -A src.services.celery_app worker --loglevel=info

# Start all services with Docker Compose
docker-up:
	docker-compose up -d

# Start with monitoring stack
docker-up-monitoring:
	docker-compose --profile monitoring up -d

# Stop Docker Compose services
docker-down:
	docker-compose down

# View logs
logs:
	docker-compose logs -f

# Rebuild and restart
docker-rebuild:
	docker-compose up -d --build

# Clean Python cache
clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf htmlcov/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf .ruff_cache/

# Generate requirements.txt (optional)
requirements:
	pip-compile pyproject.toml -o requirements.txt

# Help
help:
	@echo "CDP Application Makefile"
	@echo ""
	@echo "Targets:"
	@echo "  install              Install production dependencies"
	@echo "  dev                  Install development dependencies"
	@echo "  test                 Run tests with coverage"
	@echo "  lint                 Run linters (ruff, mypy)"
	@echo "  format               Format code with black and ruff"
	@echo "  run                  Run API server locally"
	@echo "  worker               Run Celery worker"
	@echo "  docker-up            Start Docker Compose services"
	@echo "  docker-up-monitoring Start Docker Compose with monitoring"
	@echo "  docker-down          Stop Docker Compose services"
	@echo "  logs                 View Docker Compose logs"
	@echo "  docker-rebuild       Rebuild and restart containers"
	@echo "  clean                Clean Python cache files"
	@echo "  help                 Show this help message"
