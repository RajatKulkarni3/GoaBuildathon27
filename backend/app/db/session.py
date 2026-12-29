"""SQLite engine and session lifecycle helpers."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

from app.core.config import get_settings

_engines: dict[str, Engine] = {}


def _ensure_sqlite_dir(database_url: str) -> None:
    if database_url.startswith("sqlite:///"):
        db_path = database_url.removeprefix("sqlite:///")
        if db_path and db_path != ":memory:":
            Path(db_path).resolve().parent.mkdir(parents=True, exist_ok=True)


def get_engine(database_url: str | None = None) -> Engine:
    url = database_url or get_settings().database_url
    if url not in _engines:
        _ensure_sqlite_dir(url)
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        _engines[url] = create_engine(url, connect_args=connect_args, echo=False)
    return _engines[url]


def init_db(database_url: str | None = None) -> None:
    # Ensure models are imported so SQLModel.metadata knows all tables.
    from app.db import models as _models  # noqa: F401

    engine = get_engine(database_url)
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    engine = get_engine()
    with Session(engine) as session:
        yield session


def reset_engines() -> None:
    """Dispose cached engines (used by tests switching temp DB paths)."""
    for engine in _engines.values():
        engine.dispose()
    _engines.clear()
