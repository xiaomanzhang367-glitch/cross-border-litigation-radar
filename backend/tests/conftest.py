import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from app.db import Base  # noqa: E402
from app import models  # noqa: F401,E402


@pytest.fixture
def db_session(tmp_path):
    db_file = tmp_path / "test.sqlite3"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def client(db_session, monkeypatch):
    """FastAPI TestClient wired to a per-test SQLite via the shared db_session.
    Monkey-patches app.db.SessionLocal so anything calling SessionLocal() (score,
    notify, pipeline_status upsert) sees the same DB."""
    from fastapi.testclient import TestClient

    from app import db as db_mod
    from app.deps import get_db
    from app.main import app

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db

    class _NoClose:
        def __init__(self, real):
            self._r = real

        def close(self):
            pass

        def __getattr__(self, name):
            return getattr(self._r, name)

    monkeypatch.setattr(db_mod, "SessionLocal", lambda: _NoClose(db_session))
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def seeded_client(client, db_session):
    from app.enrich.run_enrich import enrich_all
    from app.ingest.courtlistener import ingest_samples
    from app.scoring.run_scoring import score_all

    ingest_samples(session=db_session)
    enrich_all(session=db_session)
    score_all(session=db_session)
    return client
