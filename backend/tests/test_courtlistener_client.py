import asyncio

import httpx
import pytest

from app.ingest.courtlistener import (
    CourtListenerClient,
    _parse_dt,
    ingest_samples,
    upsert_docket,
    upsert_parties,
)
from app.models import Court, Docket


def test_parse_dt_handles_iso_and_z():
    assert _parse_dt("2026-07-10T00:00:00Z") is not None
    assert _parse_dt("2026-07-10") is not None
    assert _parse_dt(None) is None
    assert _parse_dt("garbage") is None


def test_upsert_docket_and_parties_idempotent(db_session):
    docket_data = {
        "id": 999,
        "court": "nysd",
        "docket_number": "1:26-cv-00001",
        "case_name": "Test v. Shenzhen Foo Co Ltd",
        "date_filed": "2026-07-10",
    }
    row = upsert_docket(db_session, docket_data)
    upsert_parties(db_session, row, [{"name": "Shenzhen Foo Co Ltd", "party_types": [{"name": "Defendant"}]}])
    db_session.commit()

    row2 = upsert_docket(db_session, docket_data)
    upsert_parties(db_session, row2, [{"name": "Shenzhen Foo Co Ltd", "party_types": [{"name": "Defendant"}]}])
    db_session.commit()

    assert db_session.query(Docket).count() == 1
    assert db_session.query(Court).filter_by(courtlistener_id="nysd").count() == 1
    assert len(row2.parties) == 1


def test_client_retries_on_429_then_succeeds():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(429, headers={"Retry-After": "0"}, json={})
        return httpx.Response(200, json={"results": [{"id": 1}], "next": None})

    transport = httpx.MockTransport(handler)

    async def go():
        cl = CourtListenerClient(token="fake")
        cl._client = httpx.AsyncClient(transport=transport, headers={"Authorization": "Token fake"})
        cl._min_interval = 0.0
        items = [x async for x in cl.paginate("dockets/", max_items=1)]
        await cl.close()
        return items

    items = asyncio.run(go())
    assert calls["n"] == 2
    assert items == [{"id": 1}]


def test_client_raises_401_when_unauthorized():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"detail": "Auth required"})

    transport = httpx.MockTransport(handler)

    async def go():
        cl = CourtListenerClient(token=None)
        cl._client = httpx.AsyncClient(transport=transport)
        cl._min_interval = 0.0
        with pytest.raises(httpx.HTTPStatusError):
            async for _ in cl.paginate("dockets/", max_items=1):
                pass
        await cl.close()

    asyncio.run(go())


def test_ingest_samples_populates_db(db_session, monkeypatch):
    from app import db as db_mod

    class _NoCloseSession:
        def __init__(self, real):
            self._real = real

        def close(self):
            pass

        def __getattr__(self, name):
            return getattr(self._real, name)

    monkeypatch.setattr(db_mod, "SessionLocal", lambda: _NoCloseSession(db_session))
    counts = ingest_samples()
    assert counts["dockets"] == 5
    assert counts["courts"] == 4
    assert counts["parties"] >= 12
