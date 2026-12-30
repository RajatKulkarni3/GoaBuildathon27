@echo off
setlocal
cd /d "%~dp0"

docker info >nul 2>&1
if %ERRORLEVEL%==0 (
  docker compose up --build
  exit /b %ERRORLEVEL%
)

echo Docker daemon is not running; starting locally with uv on http://127.0.0.1:8000 ...
if not exist "frontend\dist" (
  pushd frontend
  call npm ci || exit /b 1
  call npm run build || exit /b 1
  popd
)
call uv sync --frozen --no-dev --extra analysis --extra ml || exit /b 1
call uv run uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
