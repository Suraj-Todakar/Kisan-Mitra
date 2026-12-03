import logging
import os
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.core.config import settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base declarative class for all SQLAlchemy ORM models."""


def _build_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        return create_engine(
            url,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True,
        )
    connect_args = {"connect_timeout": 2} if url.startswith("mysql") else {}
    return create_engine(
        url,
        connect_args=connect_args,
        pool_pre_ping=True,
        pool_recycle=3600,
    )


def create_db_engine() -> tuple[Engine, str]:
    """Create the primary DB engine (MySQL), falling back to SQLite in dev if unreachable."""
    if os.getenv("KISANMITRA_TESTING") == "1":
        test_engine = _build_engine("sqlite:///:memory:")
        return test_engine, "sqlite"

    primary_url = settings.DATABASE_URL
    engine = _build_engine(primary_url)

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return engine, engine.dialect.name
    except Exception as exc:
        if not settings.USE_SQLITE_FALLBACK or primary_url.startswith("sqlite"):
            raise
        logger.warning(
            "Primary database (%s) is unreachable (%s). Falling back to SQLite dev database: %s",
            primary_url.split("@")[-1],
            exc.__class__.__name__,
            settings.SQLITE_FALLBACK_URL,
        )
        engine.dispose()
        fallback_engine = _build_engine(settings.SQLITE_FALLBACK_URL)
        return fallback_engine, fallback_engine.dialect.name


engine, active_db_dialect = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a transactional database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(target_engine: Engine | None = None) -> None:
    """Import all models and create tables if they do not exist."""
    import backend.models  # noqa: F401

    Base.metadata.create_all(bind=target_engine or engine)


def get_db_backend_info() -> dict[str, str]:
    return {"dialect": active_db_dialect}
