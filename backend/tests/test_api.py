"""End-to-end API tests using FastAPI TestClient over a per-test SQLite DB."""
from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from app import db as db_mod
from app.deps import get_db
from app.enrich.run_enrich import enrich_all
from app.ingest.courtlistener import ingest_samples
from app.main import app
from app.scoring.run_scoring import score_all


@pytest.fixture
def client(db_session, monkeypatch):
    # Route every FastAPI-dependency SessionLocal call to the shared test session.
    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    # Also patch the module-level SessionLocal so score_all / notify use the same DB.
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
    ingest_samples(session=db_session)
    enrich_all(session=db_session)
    score_all(session=db_session)
    return client


def _register_and_token(c: TestClient, email: str = "pm@example.com") -> str:
    r = c.post("/api/auth/register", json={"email": email, "password": "pw12345", "display_name": "PM"})
    assert r.status_code == 201, r.text
    return r.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# -------- auth --------

def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_register_login_me_flow(client):
    tok = _register_and_token(client)
    me = client.get("/api/auth/me", headers=_auth(tok))
    assert me.status_code == 200
    assert me.json()["email"] == "pm@example.com"

    dup = client.post(
        "/api/auth/register",
        json={"email": "pm@example.com", "password": "pw12345"},
    )
    assert dup.status_code == 409

    login = client.post("/api/auth/login", json={"email": "pm@example.com", "password": "pw12345"})
    assert login.status_code == 200
    assert login.json()["access_token"]


def test_me_requires_auth(client):
    assert client.get("/api/auth/me").status_code == 401


def test_login_wrong_password_401(client):
    _register_and_token(client)
    r = client.post("/api/auth/login", json={"email": "pm@example.com", "password": "wrong"})
    assert r.status_code == 401


# -------- dockets --------

def test_list_dockets_filters(seeded_client):
    all_ = seeded_client.get("/api/dockets").json()
    assert all_["total"] == 5

    china = seeded_client.get("/api/dockets?china_only=true").json()
    assert china["total"] == 4

    critical = seeded_client.get("/api/dockets?tier=CRITICAL").json()
    assert critical["total"] == 2

    ny = seeded_client.get("/api/dockets?court=nysd").json()
    assert ny["total"] == 1

    search = seeded_client.get("/api/dockets?q=Nintendo").json()
    assert search["total"] == 1
    assert "Nintendo" in search["items"][0]["case_name"]

    bad = seeded_client.get("/api/dockets?tier=BOGUS")
    assert bad.status_code == 422


def test_docket_detail_includes_parties_and_signals(seeded_client):
    items = seeded_client.get("/api/dockets?q=Sunpower").json()["items"]
    d_id = items[0]["id"]
    detail = seeded_client.get(f"/api/dockets/{d_id}").json()
    assert detail["china_signal"]["is_china"] is True
    assert detail["risk_score"]["tier"] in ("HIGH", "CRITICAL")
    assert any("zhejiang" in p["name"].lower() for p in detail["parties"])


def test_docket_not_found(seeded_client):
    assert seeded_client.get("/api/dockets/999999").status_code == 404


# -------- watchlists --------

def test_watchlist_crud_scoped_to_user(seeded_client):
    tok_a = _register_and_token(seeded_client, "a@example.com")
    tok_b = _register_and_token(seeded_client, "b@example.com")

    r = seeded_client.post(
        "/api/watchlists",
        json={"label": "brand-x", "keyword": "Shenzhen"},
        headers=_auth(tok_a),
    )
    assert r.status_code == 201, r.text
    wl_id = r.json()["id"]

    # A sees the wl, B sees empty
    assert len(seeded_client.get("/api/watchlists", headers=_auth(tok_a)).json()) == 1
    assert seeded_client.get("/api/watchlists", headers=_auth(tok_b)).json() == []

    # B cannot delete A's wl
    assert seeded_client.delete(f"/api/watchlists/{wl_id}", headers=_auth(tok_b)).status_code == 404

    # Dup keyword rejected
    dup = seeded_client.post(
        "/api/watchlists",
        json={"label": "another", "keyword": "Shenzhen"},
        headers=_auth(tok_a),
    )
    assert dup.status_code == 409

    # A can delete
    assert seeded_client.delete(f"/api/watchlists/{wl_id}", headers=_auth(tok_a)).status_code == 204


# -------- law firms --------

def test_law_firm_create_list_claim(seeded_client):
    tok = _register_and_token(seeded_client)
    r = seeded_client.post(
        "/api/law-firms",
        json={"name": "Silk Road Legal", "region": "BOTH", "specialties": ["IP", "承认执行"]},
    )
    assert r.status_code == 201, r.text
    fid = r.json()["id"]

    listing = seeded_client.get("/api/law-firms").json()
    assert any(f["name"] == "Silk Road Legal" for f in listing)

    d_id = seeded_client.get("/api/dockets?q=Nintendo").json()["items"][0]["id"]
    claim = seeded_client.post(f"/api/law-firms/{fid}/claim/{d_id}", headers=_auth(tok))
    assert claim.status_code == 200
    assert claim.json()["status"] == "claimed"

    leads = seeded_client.get(f"/api/law-firms/{fid}/leads").json()
    assert len(leads) == 1

    assert seeded_client.post(f"/api/law-firms/{fid}/claim/{d_id}").status_code == 401


# -------- service defect checklist --------

def test_service_defect_checklist_for_china_docket(seeded_client):
    d_id = seeded_client.get("/api/dockets?q=Sunpower").json()["items"][0]["id"]
    r = seeded_client.get(f"/api/dockets/{d_id}/service-defect-checklist").json()
    assert r["docket_id"] == d_id
    assert len(r["items"]) >= 6
    applied = [i for i in r["items"] if i["applies"]]
    assert len(applied) >= 5
    assert "海牙" in r["markdown"] or "Hague" in r["markdown"]
    assert "china_enforcement_defense_package" in {i["key"] for i in r["items"]}


def test_service_defect_checklist_for_non_china_docket(seeded_client):
    d_id = seeded_client.get("/api/dockets?q=Broadcom").json()["items"][0]["id"]
    r = seeded_client.get(f"/api/dockets/{d_id}/service-defect-checklist").json()
    china_only_items = [i for i in r["items"] if i["applies"] and i["key"] != "answer_deadline_status"]
    assert china_only_items == []
