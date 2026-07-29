.PHONY: help install dev test build clean docker-up docker-down

help:
	@echo "DevPilot CLI Commands"
	@echo "install   - Install all dependencies"
	@echo "dev       - Start development servers"
	@echo "test      - Run all tests"
	@echo "build     - Build production bundles"
	@echo "clean     - Clean build artifacts"
	@echo "docker-up - Start Docker containers"
	@echo "docker-down - Stop Docker containers"

install:
	cd backend && pip install -r requirements.txt
	cd frontend && npm install

dev:
	@echo "Starting DevPilot in development mode..."
	docker-compose -f docker-compose.yml up

test:
	cd backend && pytest
	cd frontend && npm run test

build:
	cd backend && python -m pytest
	cd frontend && npm run build

clean:
	rm -rf backend/dist backend/__pycache__
	rm -rf frontend/dist frontend/node_modules
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

docker-up:
	docker-compose -f docker-compose.yml up -d

docker-down:
	docker-compose -f docker-compose.yml down
