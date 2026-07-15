"""Notify dispatch + email/webhook stub tests."""
from __future__ import annotations

from app import db as db_mod
from app.enrich.run_enrich import enrich_all
from app.ingest.courtlistener import ingest_samples
from app.models import Alert, User, Watchlist
from app.notify.dispatch import scan_and_dispatch
from app.notify.email import send_email_sync
from app.notify.webhook import send_feishu, send_wecom
from app.scoring.run_scoring import score_all


class _NoClose:
    def __init__(self, real):
        self._r = real

    def close(self):
        pass

    def __getattr__(self, name):
        return getattr(self._r, name)


def test_email_falls_back_to_console_when_smtp_missing(capsys):
    result = send_email_sync("user@example.com", "hi", "body")
    assert result["delivered"] is False
    assert result["mode"] == "console"
    out = capsys.readouterr().out
    assert "[DEV EMAIL]" in out
    assert "user@example.com" in out


def test_webhook_returns_placeholder_when_url_missing():
    r1 = send_feishu("x", "y")
    r2 = send_wecom("x", "y")
    assert r1["delivered"] is False
    assert "H04" in r1["reason"]
    assert r2["delivered"] is False
    assert "H04" in r2["reason"]


def test_scan_dispatch_end_to_end(db_session, monkeypatch, capsys):
    monkeypatch.setattr(db_mod, "SessionLocal", lambda: _NoClose(db_session))

    ingest_samples(session=db_session)
    enrich_all(session=db_session)
    score_all(session=db_session)

    u = User(email="pm@example.com", hashed_password="x", display_name="PM")
    db_session.add(u)
    db_session.flush()
    db_session.add(Watchlist(user_id=u.id, label="brand", keyword="Shenzhen"))
    db_session.commit()

    counts = scan_and_dispatch(session=db_session)
    assert counts["alerts_new"] >= 1
    assert counts["notifications"] >= 1
    assert db_session.query(Alert).count() >= 1

    out = capsys.readouterr().out
    assert "[DEV EMAIL]" in out
    assert "pm@example.com" in out


def test_scan_dispatch_idempotent(db_session, monkeypatch):
    monkeypatch.setattr(db_mod, "SessionLocal", lambda: _NoClose(db_session))
    ingest_samples(session=db_session)
    enrich_all(session=db_session)
    score_all(session=db_session)

    u = User(email="q@example.com", hashed_password="x")
    db_session.add(u)
    db_session.flush()
    db_session.add(Watchlist(user_id=u.id, label="brand", keyword="Zhejiang"))
    db_session.commit()

    c1 = scan_and_dispatch(session=db_session)
    c2 = scan_and_dispatch(session=db_session)
    assert c1["alerts_new"] >= 1
    assert c2["alerts_new"] == 0  # no duplicates on rerun
