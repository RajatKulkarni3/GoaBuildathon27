.PHONY: help setup lint format test build e2e openapi-types up down android-sync android-debug usb

help:
	@echo "Available targets:"
	@echo "  setup          Install backend (uv) and frontend (npm) dependencies"
	@echo "  lint           Run Ruff and frontend TypeScript/lint checks"
	@echo "  format         Format backend Python code with Ruff"
	@echo "  test           Run pytest and Vitest"
	@echo "  build          Build frontend production bundle"
	@echo "  e2e            Run Playwright smoke tests"
	@echo "  openapi-types  Regenerate frontend/src/api/schema.d.ts from FastAPI OpenAPI"
	@echo "  up             Start service on 127.0.0.1:8000 with Docker Compose"
	@echo "  down           Stop Docker Compose service"
	@echo "  android-sync   Build frontend and sync into Capacitor Android project"
	@echo "  android-debug  Build Android debug APK (requires JDK 21 and Android SDK)"
	@echo "  usb            Forward phone tcp:8000 to computer tcp:8000 via adb"

setup:
	uv sync --extra dev
	cd frontend && npm ci

lint:
	uv run ruff check .
	uv run ruff format --check .
	cd frontend && npm run lint

format:
	uv run ruff format .
	uv run ruff check --fix .

test:
	uv run pytest
	cd frontend && npm run test

build:
	cd frontend && npm run build

e2e:
	cd frontend && npm run test:e2e

openapi-types:
	uv run python -c "import json, sys; sys.path.insert(0, 'backend'); from app.main import app; print(json.dumps(app.openapi(), indent=2))" > /tmp/apkrisk-openapi.json
	cd frontend && npx openapi-typescript /tmp/apkrisk-openapi.json -o src/api/schema.d.ts
	rm -f /tmp/apkrisk-openapi.json

up:
	docker compose up --build

down:
	docker compose down

android-sync: build
	cd frontend && npx cap sync android

android-debug: android-sync
	cd frontend/android && JAVA_HOME="$${JAVA_HOME:-/usr/lib/jvm/java-21-openjdk-amd64}" ./gradlew assembleDebug

usb:
	./scripts/connect-usb.sh
