from __future__ import annotations

import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from .config import get_settings


class Base(DeclarativeBase):
    pass


def get_engine():
    settings = get_settings()
    engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
    return engine


ENGINE = get_engine()
SessionLocal = sessionmaker(bind=ENGINE, autoflush=False, autocommit=False)


log = logging.getLogger(__name__)


def ensure_schema() -> None:
    """Ensure all tables exist using SQLAlchemy metadata.create_all."""
    Base.metadata.create_all(bind=ENGINE)
    log.info("Database schema ensured (create_all).")
