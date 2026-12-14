"""
SQLAlchemy engine / session management.

The application is written against the SQLAlchemy 2.0 ORM and works with
SQLite, PostgreSQL and MySQL.  Only the ``DATABASE_URL`` changes.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import DATABASE_URL

logger = logging.getLogger("opencheckai.db")


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def _engine_kwargs(url: str) -> dict:
    kwargs: dict = {"pool_pre_ping": True, "future": True}
    if url.startswith("sqlite"):
        # FastAPI serves requests from a threadpool -> the connection must be
        # usable across threads.
        kwargs["connect_args"] = {"check_same_thread": False}
    return kwargs


engine = create_engine(DATABASE_URL, **_engine_kwargs(DATABASE_URL))

if DATABASE_URL.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _record):  # pragma: no cover
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)


def get_db() -> Iterator[Session]:
    """FastAPI dependency yielding a scoped session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables that do not exist yet and add missing columns."""
    from . import models  # noqa: F401  (import registers the mappers)

    Base.metadata.create_all(bind=engine)
    _add_missing_columns()
    logger.info("Database initialised (%s)", DATABASE_URL.split("://")[0])


# Columns added after the first release.  ``create_all`` never alters an
# existing table, so they are added explicitly.
_EXPECTED_COLUMNS = {
    "users": {
        "token_version": "INTEGER NOT NULL DEFAULT 1",
    },
    "analyses": {
        "sentence_matches": "JSON NOT NULL DEFAULT '[]'",
        "ai_detection": "JSON NOT NULL DEFAULT '{}'",
    },
    "analysis_matches": {
        "containment_score": "FLOAT NOT NULL DEFAULT 0.0",
    },
}


def _add_missing_columns() -> None:
    """Add columns that exist in the models but not yet in the database."""
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    for table, columns in _EXPECTED_COLUMNS.items():
        if table not in existing_tables:
            continue
        present = {column["name"] for column in inspector.get_columns(table)}
        for name, ddl in columns.items():
            if name in present:
                continue
            try:
                with engine.begin() as connection:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
                logger.info("Added column %s.%s", table, name)
            except Exception:
                logger.exception("Could not add column %s.%s", table, name)
