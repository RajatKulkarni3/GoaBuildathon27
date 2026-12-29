"""FastAPI entrypoint for Vigil (APK Risk Analyser)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.analysis.model_runner import load_model_metadata
from app.api.routes import router as api_router
from app.api.schemas import HealthResponse
from app.core.config import get_settings
from app.db.session import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    init_db(settings.database_url)
    yield


app = FastAPI(
    title="Vigil — APK Risk Analyser",
    version="0.2.0",
    description=(
        "Static-first APK risk analyser helping non-technical users decide before installing. "
        "Never executes uploaded APKs on the host or phone; works fully without an LLM key."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(api_router)


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    """Return service health and runtime capability flags."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service="apk-risk-analyser",
        version="0.2.0",
        stage="B",
        wifi_mode=settings.wifi_mode,
        llm_enabled=settings.llm_enabled,
        model_available=load_model_metadata(settings.models_dir) is not None,
        sandbox_enabled=settings.sandbox_enabled,
    )


def _resolve_frontend_dist() -> Path:
    return get_settings().frontend_dist.resolve()


@app.get("/{full_path:path}", include_in_schema=False)
def serve_spa(full_path: str) -> FileResponse:
    """Serve static assets from frontend/dist or fall back to index.html."""
    if full_path.startswith("api/") or full_path == "api":
        raise HTTPException(status_code=404, detail="API endpoint not found.")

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
