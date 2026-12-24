"""FastAPI entrypoint for Stage A hello-world shell."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

DEFAULT_CORS_ORIGINS = (
    "http://localhost",
    "https://localhost",
    "http://127.0.0.1",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)


class HealthResponse(BaseModel):
    status: str
    service: str
    stage: str


def _allowed_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "")
    if not raw.strip():
        return list(DEFAULT_CORS_ORIGINS)
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


def _resolve_frontend_dist() -> Path:
    configured = os.getenv("FRONTEND_DIST")
    if configured:
        return Path(configured).resolve()
    return (Path(__file__).resolve().parents[2] / "frontend" / "dist").resolve()


app = FastAPI(
    title="APK Risk Analyser",
    version="0.1.0",
    description="Stage A setup shell — health endpoint and built frontend host only.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    """Return service health for web, Docker, and USB Android shell checks."""
    return HealthResponse(status="ok", service="apk-risk-analyser", stage="A")


@app.get("/{full_path:path}", include_in_schema=False)
def serve_spa(full_path: str) -> FileResponse:
    """Serve static assets from frontend/dist or fall back to index.html."""
    if full_path.startswith("api/") or full_path == "api":
        raise HTTPException(status_code=404, detail="API endpoint not implemented yet (Stage A).")

    dist_dir = _resolve_frontend_dist()
    if not dist_dir.is_dir():
        raise HTTPException(
            status_code=503,
            detail="Frontend build not found. Run 'cd frontend && npm run build'.",
        )

    if full_path:
        candidate = (dist_dir / full_path).resolve()
        if candidate.is_relative_to(dist_dir) and candidate.is_file():
            return FileResponse(candidate)

    index_file = dist_dir / "index.html"
    if not index_file.is_file():
        raise HTTPException(status_code=503, detail="Frontend index.html missing.")
    return FileResponse(index_file)
