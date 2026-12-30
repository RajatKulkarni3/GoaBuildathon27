# Stage 1: Build frontend static bundle
FROM node:24-slim AS frontend-build
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: Slim Python 3.12 runtime (non-root user, full analysis & ML dependencies)
FROM python:3.12-slim AS runtime

COPY --from=ghcr.io/astral-sh/uv:0.13.14 /uv /uvx /usr/local/bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    FRONTEND_DIST=/app/frontend/dist \
    DATABASE_URL=sqlite:////app/data/apkrisk.db \
    UPLOAD_DIR=/app/uploads

WORKDIR /app

COPY pyproject.toml uv.lock .python-version README.md LICENSE ./
COPY backend/ ./backend/
COPY rules/ ./rules/
COPY ml/ ./ml/
COPY --from=frontend-build /src/frontend/dist ./frontend/dist

RUN uv sync --frozen --no-dev --extra analysis --extra ml \
    && groupadd --system --gid 10001 appuser \
    && useradd --system --uid 10001 --gid appuser --home-dir /app --shell /usr/sbin/nologin appuser \
    && mkdir -p /app/data /app/uploads /app/models \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["/app/.venv/bin/uvicorn", "app.main:app", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000"]
