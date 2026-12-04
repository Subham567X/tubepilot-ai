from __future__ import annotations

from collections.abc import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


def _build_engine():
    settings = get_settings()
    url = settings.database_url
    connect_args = {}
    if url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    engine = create_engine(
        url,
        connect_args=connect_args,
        pool_pre_ping=True,
        future=True,
    )
    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    return engine


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db() -> None:
    from sqlalchemy import inspect, text
    from . import models  # noqa: F401
    Base.metadata.create_all(bind=engine)

    # Additive schema upgrade for existing dev databases without dropping data
    insp = inspect(engine)
    additive_columns = {
        "branding_profiles": [
            ("channel_intro", "TEXT"),
            ("target_audience_profile", "TEXT"),
            ("brand_voice", "TEXT"),
            ("brand_identity", "TEXT"),
            ("languages", "TEXT DEFAULT '[\"en\"]'"),
            ("localized_content", "TEXT DEFAULT '{}'"),
            ("social_links", "TEXT DEFAULT '{}'"),
        ],
        "seo_metadata_versions": [
            ("short_description", "TEXT"),
            ("primary_keywords", "TEXT DEFAULT '[]'"),
            ("secondary_keywords", "TEXT DEFAULT '[]'"),
            ("long_tail_keywords", "TEXT DEFAULT '[]'"),
            ("search_intent_suggestions", "TEXT DEFAULT '[]'"),
            ("trending_topic_suggestions", "TEXT DEFAULT '[]'"),
            ("chapters", "TEXT DEFAULT '[]'"),
            ("keyword_relevance_notes", "TEXT DEFAULT '[]'"),
            ("languages", "TEXT DEFAULT '[\"en\"]'"),
            ("localized_seo", "TEXT DEFAULT '{}'"),
        ],
        "automation_policies": [
            ("preferred_languages", "TEXT DEFAULT '[\"en\"]'"),
        ],
    }
    with engine.begin() as conn:
        for table, cols in additive_columns.items():
            if table in insp.get_table_names():
                existing = {c["name"] for c in insp.get_columns(table)}
                for col_name, col_type in cols:
                    if col_name not in existing:
                        conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type}"))


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
