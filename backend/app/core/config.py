"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    return int(raw)


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    return float(raw)


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Central runtime settings with safe defaults (localhost, static-only, no LLM key)."""

    host: str = field(default_factory=lambda: os.getenv("HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: _env_int("PORT", 8000))
    max_upload_mb: int = field(default_factory=lambda: _env_int("MAX_UPLOAD_MB", 100))
    max_uncompressed_mb: int = field(default_factory=lambda: _env_int("MAX_UNCOMPRESSED_MB", 500))
    max_zip_entries: int = field(default_factory=lambda: _env_int("MAX_ZIP_ENTRIES", 15000))
    max_compression_ratio: float = field(
        default_factory=lambda: _env_float("MAX_COMPRESSION_RATIO", 100.0)
    )
    analyser_timeout_seconds: int = field(
        default_factory=lambda: _env_int("ANALYSER_TIMEOUT_SECONDS", 60)
    )
    callgraph_timeout_seconds: int = field(
        default_factory=lambda: _env_int("CALLGRAPH_TIMEOUT_SECONDS", 15)
    )

    database_url: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", f"sqlite:///{REPO_ROOT}/data/apkrisk.db")
    )
    upload_dir: Path = field(
        default_factory=lambda: Path(os.getenv("UPLOAD_DIR", str(REPO_ROOT / "uploads")))
    )
    rules_path: Path = field(
        default_factory=lambda: Path(
            os.getenv("RULES_PATH", str(REPO_ROOT / "rules/catalogue.yaml"))
        )
    )
    models_dir: Path = field(
        default_factory=lambda: Path(os.getenv("MODELS_DIR", str(REPO_ROOT / "models")))
    )
    registry_path: Path = field(
        default_factory=lambda: Path(
            os.getenv(
                "IMPERSONATION_REGISTRY_PATH", str(REPO_ROOT / "rules/impersonation_registry.yaml")
            )
        )
    )
    frontend_dist: Path = field(
        default_factory=lambda: Path(os.getenv("FRONTEND_DIST", str(REPO_ROOT / "frontend/dist")))
    )

    # Deterministic scoring weights and band thresholds (untested starting values per SPEC §7)
    rule_weight: float = field(default_factory=lambda: _env_float("SCORE_RULE_WEIGHT", 0.6))
    model_weight: float = field(default_factory=lambda: _env_float("SCORE_MODEL_WEIGHT", 0.4))
    high_risk_threshold: float = field(
        default_factory=lambda: _env_float("SCORE_HIGH_RISK_THRESHOLD", 70.0)
    )
    needs_review_threshold: float = field(
        default_factory=lambda: _env_float("SCORE_NEEDS_REVIEW_THRESHOLD", 35.0)
    )

    # Optional LLM explanations (MUST work fully when blank; off by default)
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", "").strip())
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "").strip())

    # Wi-Fi mode (opt-in, off by default; requires single-use QR token for all /api/* except pairing)
    wifi_mode: bool = field(default_factory=lambda: _env_bool("WIFI_MODE", False))
    pairing_code_ttl_seconds: int = field(
        default_factory=lambda: _env_int("PAIRING_CODE_TTL_SECONDS", 180)
    )

    # P3 Sandbox lab (opt-in, off by default)
    sandbox_enabled: bool = field(default_factory=lambda: _env_bool("SANDBOX_ENABLED", False))

    cors_origins_raw: str = field(
        default_factory=lambda: os.getenv(
            "CORS_ORIGINS",
            "http://localhost,https://localhost,http://127.0.0.1,http://localhost:5173,http://127.0.0.1:5173",
        )
    )

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def max_uncompressed_bytes(self) -> int:
        return self.max_uncompressed_mb * 1024 * 1024

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_origins_raw.split(",") if o.strip()]

    @property
    def llm_enabled(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_model)


def get_settings() -> Settings:
    """Return a fresh Settings instance reflecting current environment variables."""
    return Settings()
