from __future__ import annotations

import os
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


@pytest.fixture()
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_path = tmp_path / "test_tubepilot.db"
    storage_dir = tmp_path / "storage"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")
    monkeypatch.setenv("LOCAL_STORAGE_DIR", str(storage_dir))
    monkeypatch.setenv("OAUTH_STATE_SECRET", "test-oauth-secret-12345")
    monkeypatch.setenv("TOKEN_ENCRYPTION_KEY", "")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "")

    from app.config import get_settings
    get_settings.cache_clear()

    # Rebuild engine/session bound to temp DB
    import app.database as db_mod
    from sqlalchemy import create_engine, event
    from sqlalchemy.orm import sessionmaker

    new_engine = create_engine(f"sqlite:///{db_path.as_posix()}", connect_args={"check_same_thread": False}, future=True)

    @event.listens_for(new_engine, "connect")
    def _fk(dbapi_conn, _rec):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    db_mod.engine = new_engine
    db_mod.SessionLocal = sessionmaker(bind=new_engine, autoflush=False, autocommit=False, expire_on_commit=False)

    import app.services.scheduler_service as sched_mod
    sched_mod.SessionLocal = db_mod.SessionLocal

    db_mod.init_db()
    yield tmp_path
    get_settings.cache_clear()


@pytest.fixture()
def client(isolated_env: Path):
    from app.main import create_app
    app = create_app()
    with TestClient(app) as tc:
        yield tc
