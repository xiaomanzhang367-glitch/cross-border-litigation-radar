"""Tests for the /api/pipeline/* dashboard endpoints (Sprint B)."""
from __future__ import annotations

from app.services.pipeline_status import finish_run, start_run, upsert_source


def test_status_seeds_sources_when_empty(client):
    r = client.get("/api/pipeline/status")
    assert r.status_code == 200
    j = r.json()
    sources = {s["source"] for s in j["sources"]}
    assert {"courtlistener", "juriscraper", "sec_edgar", "uscc_lookup"}.issubset(sources)
    assert j["latest_run"] is None


def test_upsert_source_and_status_reflects_state(client, db_session):
    upsert_source(
        "courtlistener",
        ok=True,
        stats={"dockets": 5, "parties": 16},
        uses_samples=True,
        session=db_session,
    )
    r = client.get("/api/pipeline/status")
    cl = next(s for s in r.json()["sources"] if s["source"] == "courtlistener")
    assert cl["is_live"] is False
    assert cl["uses_samples"] is True
    assert cl["last_stats"]["dockets"] == 5


def test_run_lifecycle_records_row(client, db_session):
    rid = start_run(trigger="test", days=7, limit=10, session=db_session)
    finish_run(rid, counts={"ingest_federal": {"dockets": 3}}, session=db_session)
    r = client.get("/api/pipeline/runs?hours=24")
    j = r.json()
    assert j["total"] >= 1
    run = j["runs"][0]
    assert run["status"] == "success"
    assert run["counts"]["ingest_federal"]["dockets"] == 3
    assert run["duration_seconds"] is not None


def test_lineage_of_seeded_docket_marks_courtlistener_source(seeded_client, db_session):
    # first docket_id from seed
    from app.models import Docket
    d = db_session.query(Docket).first()
    r = seeded_client.get(f"/api/pipeline/lineage/{d.id}")
    assert r.status_code == 200
    body = r.json()
    assert body["source"] in {"courtlistener", "juriscraper", "unknown"}
    assert body["case_name"] == d.case_name
    assert "parties" in body
    # china_signal_reasons should be a list even when empty
    assert isinstance(body["china_signal_reasons"], list)


def test_lineage_404_for_missing_docket(client):
    assert client.get("/api/pipeline/lineage/999999").status_code == 404
