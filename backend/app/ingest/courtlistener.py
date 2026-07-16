"""CourtListener REST v4 client + docket ingestion.

Docs: https://www.courtlistener.com/help/api/rest/v4/
No auth needed for read access; a token raises the 5 req/min anonymous limit.
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Court, Docket, Party

BASE_URL = "https://www.courtlistener.com/api/rest/v4"
DEFAULT_TIMEOUT = 30.0
ANON_RPS = 4.0 / 60.0
TOKEN_RPS = 60.0 / 60.0

logger = logging.getLogger(__name__)


class CourtListenerClient:
    def __init__(self, token: str | None = None, base_url: str = BASE_URL):
        self.token = token or None
        self.base_url = base_url.rstrip("/")
        headers = {"User-Agent": "CrossBorderLitigationRadar/0.1 (+contact@radar.local)"}
        if self.token:
            headers["Authorization"] = f"Token {self.token}"
        self._client = httpx.AsyncClient(headers=headers, timeout=DEFAULT_TIMEOUT)
        self._min_interval = 1.0 / (TOKEN_RPS if self.token else ANON_RPS)
        self._last_call = 0.0
        self._lock = asyncio.Lock()

    async def close(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "CourtListenerClient":
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()

    async def _throttle(self) -> None:
        async with self._lock:
            now = asyncio.get_running_loop().time()
            wait = self._min_interval - (now - self._last_call)
            if wait > 0:
                await asyncio.sleep(wait)
            self._last_call = asyncio.get_running_loop().time()

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = path if path.startswith("http") else f"{self.base_url}/{path.lstrip('/')}"
        for attempt in range(5):
            await self._throttle()
            try:
                r = await self._client.get(url, params=params)
            except httpx.RequestError as e:
                logger.warning("CL request error %s; retry %d", e, attempt)
                await asyncio.sleep(2**attempt)
                continue
            if r.status_code == 429:
                retry_after = float(r.headers.get("Retry-After", "5"))
                logger.warning("CL 429; sleeping %.1fs", retry_after)
                await asyncio.sleep(retry_after)
                continue
            if r.status_code >= 500:
                await asyncio.sleep(2**attempt)
                continue
            r.raise_for_status()
            return r.json()
        raise RuntimeError(f"CourtListener request failed after retries: {url}")

    async def paginate(
        self, path: str, params: dict[str, Any] | None = None, max_items: int | None = None
    ) -> AsyncIterator[dict[str, Any]]:
        yielded = 0
        next_url: str | None = None
        first = True
        while True:
            if first:
                data = await self._get(path, params)
                first = False
            else:
                assert next_url is not None
                data = await self._get(next_url)
            for item in data.get("results", []):
                yield item
                yielded += 1
                if max_items and yielded >= max_items:
                    return
            next_url = data.get("next")
            if not next_url:
                return

    async def list_courts(self, jurisdiction: str | None = None, max_items: int = 5000):
        params: dict[str, Any] = {}
        if jurisdiction:
            params["jurisdiction"] = jurisdiction
        async for court in self.paginate("courts/", params, max_items=max_items):
            yield court

    async def list_recent_dockets(
        self,
        days: int = 7,
        court_ids: list[str] | None = None,
        max_items: int = 200,
    ):
        since = (datetime.now(timezone.utc) - timedelta(days=days)).date().isoformat()
        params: dict[str, Any] = {
            "date_filed__gte": since,
            "order_by": "-date_filed",
        }
        if court_ids:
            params["court__id__in"] = ",".join(court_ids)
        async for docket in self.paginate("dockets/", params, max_items=max_items):
            yield docket

    async def list_parties_for_docket(self, docket_id: int, max_items: int = 200):
        params = {"docket": docket_id}
        async for p in self.paginate("parties/", params, max_items=max_items):
            yield p


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None


def _extract_court_id(docket: dict[str, Any]) -> str | None:
    court = docket.get("court")
    if isinstance(court, dict):
        return court.get("id") or court.get("resource_uri", "").rstrip("/").rsplit("/", 1)[-1] or None
    if isinstance(court, str) and court:
        return court.rstrip("/").rsplit("/", 1)[-1]
    return docket.get("court_id")


def upsert_court(db: Session, court_data: dict[str, Any]) -> Court:
    cid = str(court_data.get("id") or court_data.get("resource_uri", "").rstrip("/").rsplit("/", 1)[-1])
    row = db.query(Court).filter_by(courtlistener_id=cid).one_or_none()
    if row is None:
        row = Court(
            courtlistener_id=cid,
            full_name=court_data.get("full_name") or court_data.get("short_name") or cid,
            jurisdiction=court_data.get("jurisdiction") or "",
            citation_string=court_data.get("citation_string"),
            url=court_data.get("url"),
        )
        db.add(row)
        db.flush()
    return row


def _ensure_court_by_id(db: Session, cl_court_id: str) -> Court:
    row = db.query(Court).filter_by(courtlistener_id=cl_court_id).one_or_none()
    if row is None:
        row = Court(
            courtlistener_id=cl_court_id,
            full_name=cl_court_id,
            jurisdiction="",
        )
        db.add(row)
        db.flush()
    return row


def upsert_docket(db: Session, docket_data: dict[str, Any]) -> Docket:
    cl_id = docket_data.get("id")
    row = db.query(Docket).filter_by(courtlistener_id=cl_id).one_or_none()
    court: Court | None = None
    court_ext = _extract_court_id(docket_data)
    if court_ext:
        court = _ensure_court_by_id(db, str(court_ext))

    if row is None:
        row = Docket(courtlistener_id=cl_id)
        db.add(row)

    row.court_id = court.id if court else row.court_id
    row.pacer_case_id = docket_data.get("pacer_case_id") or row.pacer_case_id
    row.docket_number = docket_data.get("docket_number") or row.docket_number
    row.case_name = docket_data.get("case_name") or row.case_name or "(no name)"
    row.case_name_short = docket_data.get("case_name_short") or row.case_name_short
    row.nature_of_suit = docket_data.get("nature_of_suit") or row.nature_of_suit
    row.cause = docket_data.get("cause") or row.cause
    row.date_filed = _parse_dt(docket_data.get("date_filed")) or row.date_filed
    row.date_terminated = _parse_dt(docket_data.get("date_terminated")) or row.date_terminated
    row.date_last_filing = _parse_dt(docket_data.get("date_last_filing")) or row.date_last_filing
    row.assigned_to_str = docket_data.get("assigned_to_str") or row.assigned_to_str
    row.absolute_url = docket_data.get("absolute_url") or row.absolute_url
    row.raw_json = docket_data
    db.flush()
    return row


def upsert_parties(db: Session, docket: Docket, parties: list[dict[str, Any]]) -> int:
    existing = {p.name.lower(): p for p in docket.parties}
    n = 0
    for pd in parties:
        name = pd.get("name") or ""
        if not name:
            continue
        low = name.lower()
        if low in existing:
            row = existing[low]
        else:
            row = Party(docket_id=docket.id, name=name)
            db.add(row)
            existing[low] = row
        role = pd.get("party_types") or pd.get("type")
        if isinstance(role, list) and role:
            first = role[0]
            if isinstance(first, dict):
                row.party_type = (first.get("name") or "").lower() or row.party_type
            elif isinstance(first, str):
                row.party_type = first.lower()
        elif isinstance(role, str):
            row.party_type = role.lower()
        row.extra = pd
        n += 1
    db.flush()
    return n


def ingest_samples(session: "Session | None" = None) -> dict[str, int]:
    """Fallback path: no token → load built-in sample dockets so the pipeline
    can be demoed end-to-end. See app/ingest/samples.py."""
    from sqlalchemy.orm import Session  # noqa: F401

    from app.db import SessionLocal
    from app.ingest.samples import SAMPLE_COURTS, SAMPLE_DOCKETS

    counts = {"dockets": 0, "parties": 0, "courts": 0}
    db = session or SessionLocal()
    own_session = session is None
    try:
        for c in SAMPLE_COURTS:
            upsert_court(db, c)
            counts["courts"] += 1
        for original in SAMPLE_DOCKETS:
            d = dict(original)  # don't mutate the module-level fixture
            parties = d.pop("_sample_parties", [])
            docket_row = upsert_docket(db, d)
            counts["dockets"] += 1
            counts["parties"] += upsert_parties(db, docket_row, parties)
        db.commit()
    finally:
        if own_session:
            db.close()
    return counts


async def run_ingest(
    days: int = 7,
    limit: int = 50,
    fetch_parties: bool = True,
    force_samples: bool = False,
) -> dict[str, int]:
    """Live ingest via CourtListener API. Falls back to sample data if no token
    (v4 /dockets/ now requires auth; anonymous returns 401)."""
    from app.db import SessionLocal

    settings = get_settings()
    if force_samples or not settings.courtlistener_token:
        logger.warning(
            "No COURTLISTENER_TOKEN set — using bundled sample dockets. "
            "Add token to backend/.env to hit live API."
        )
        sc = ingest_samples()
        sc["_used_samples"] = True
        return sc

    counts = {"dockets": 0, "parties": 0, "_used_samples": False}
    async with CourtListenerClient(token=settings.courtlistener_token) as cl:
        db = SessionLocal()
        try:
            async for d in cl.list_recent_dockets(days=days, max_items=limit):
                docket_row = upsert_docket(db, d)
                counts["dockets"] += 1
                if fetch_parties and d.get("id"):
                    party_list = [p async for p in cl.list_parties_for_docket(d["id"], max_items=50)]
                    counts["parties"] += upsert_parties(db, docket_row, party_list)
                if counts["dockets"] % 10 == 0:
                    db.commit()
            db.commit()
        finally:
            db.close()
    return counts
