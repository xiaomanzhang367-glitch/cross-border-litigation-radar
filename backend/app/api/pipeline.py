"""Data-engine dashboard endpoints.

/api/pipeline/status  — source cards + latest run summary
/api/pipeline/runs    — timeline of recent pipeline passes (default last 24h)
/api/pipeline/lineage/{docket_id} — per-case data provenance for the case detail
                                    "数据溯源" section
/api/pipeline/logs    — Server-Sent Events stream of the current run's log tail
                        (falls back to poll if no log file yet).
"""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session, selectinload

from app.deps import get_db
from app.models import (
    ChinaSignal,
    Court,
    Docket,
    IngestSourceStatus,
    Party,
    PipelineRun,
    RiskScore,
    UsccRecord,
)
from app.services.pipeline_status import SOURCES

router = APIRouter(prefix="/api/pipeline", tags=["pipeline"])


class SourceCard(BaseModel):
    source: str
    display_name: str
    kind: str
    homepage: str | None = None
    is_live: bool
    uses_samples: bool
    last_success_at: datetime | None = None
    last_error_at: datetime | None = None
    last_error: str | None = None
    last_stats: dict[str, Any] | None = None
    total_records: int


class RunSummary(BaseModel):
    id: int
    started_at: datetime
    finished_at: datetime | None
    duration_seconds: float | None
    status: str
    trigger: str
    counts: dict[str, Any] | None
    error: str | None = None


class StatusResponse(BaseModel):
    sources: list[SourceCard]
    latest_run: RunSummary | None
    now: datetime


def _seed_missing_sources(db: Session) -> None:
    known = {r.source for r in db.query(IngestSourceStatus.source).all() if r}
    for src, meta in SOURCES.items():
        if src not in known:
            db.add(
                IngestSourceStatus(
                    source=src,
                    display_name=meta["display_name"],
                    kind=meta["kind"],
                    homepage=meta.get("homepage"),
                )
            )
    if known != set(SOURCES):
        db.commit()


def _run_to_summary(r: PipelineRun) -> RunSummary:
    dur = (
        (r.finished_at - r.started_at).total_seconds()
        if r.finished_at and r.started_at
        else None
    )
    return RunSummary(
        id=r.id,
        started_at=r.started_at,
        finished_at=r.finished_at,
        duration_seconds=round(dur, 2) if dur is not None else None,
        status=r.status,
        trigger=r.trigger,
        counts=r.counts,
        error=r.error,
    )


@router.get("/status", response_model=StatusResponse)
def status(db: Session = Depends(get_db)) -> StatusResponse:
    _seed_missing_sources(db)
    rows = db.query(IngestSourceStatus).order_by(IngestSourceStatus.source).all()
    cards = [
        SourceCard(
            source=r.source,
            display_name=r.display_name,
            kind=r.kind,
            homepage=r.homepage,
            is_live=r.is_live,
            uses_samples=r.uses_samples,
            last_success_at=r.last_success_at,
            last_error_at=r.last_error_at,
            last_error=r.last_error,
            last_stats=r.last_stats,
            total_records=r.total_records,
        )
        for r in rows
    ]
    latest = (
        db.query(PipelineRun).order_by(PipelineRun.started_at.desc()).first()
    )
    return StatusResponse(
        sources=cards,
        latest_run=_run_to_summary(latest) if latest else None,
        now=datetime.utcnow(),
    )


class RunsResponse(BaseModel):
    total: int
    runs: list[RunSummary]


@router.get("/runs", response_model=RunsResponse)
def runs(
    hours: int = Query(default=24, ge=1, le=24 * 30),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> RunsResponse:
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    q = (
        db.query(PipelineRun)
        .filter(PipelineRun.started_at >= cutoff)
        .order_by(PipelineRun.started_at.desc())
    )
    total = q.count()
    rows = q.limit(limit).all()
    return RunsResponse(total=total, runs=[_run_to_summary(r) for r in rows])


class LineagePartyItem(BaseModel):
    name: str
    party_type: str | None
    is_matched_china: bool
    uscc_matched: bool
    uscc_provider: str | None = None
    uscc: str | None = None
    name_cn: str | None = None
    province: str | None = None
    manual_verify_url: str | None = None


class LineageResponse(BaseModel):
    docket_id: int
    case_name: str
    source: str  # courtlistener / juriscraper / unknown
    source_display: str
    source_kind: str
    court_id: str | None
    court_name: str | None
    docket_number: str | None
    absolute_url: str | None
    ingested_at: datetime
    china_signal_reasons: list[str]
    china_confidence: float | None
    risk_factors: list[dict] | None
    parties: list[LineagePartyItem]


@router.get("/lineage/{docket_id}", response_model=LineageResponse)
def lineage(docket_id: int, db: Session = Depends(get_db)) -> LineageResponse:
    d = (
        db.query(Docket)
        .options(
            selectinload(Docket.court),
            selectinload(Docket.parties).selectinload(Party.uscc_record),
            selectinload(Docket.china_signal),
            selectinload(Docket.risk_score),
        )
        .filter(Docket.id == docket_id)
        .one_or_none()
    )
    if not d:
        raise HTTPException(status_code=404, detail="docket not found")

    # State-court opinions carry docket_id < 0 (synthetic) and courtlistener_id is None.
    if d.courtlistener_id is not None:
        source = "courtlistener"
    elif d.court and d.court.jurisdiction == "S":
        source = "juriscraper"
    else:
        source = "unknown"
    meta = SOURCES.get(source, {})

    matched_names = set()
    if d.china_signal and d.china_signal.matched_parties:
        for mp in d.china_signal.matched_parties:
            if isinstance(mp, dict) and mp.get("name"):
                matched_names.add(mp["name"])

    parties = []
    for p in d.parties:
        rec = p.uscc_record
        parties.append(
            LineagePartyItem(
                name=p.name,
                party_type=p.party_type,
                is_matched_china=p.name in matched_names,
                uscc_matched=bool(rec and rec.matched),
                uscc_provider=rec.provider if rec else None,
                uscc=rec.uscc if rec else None,
                name_cn=rec.name_cn if rec else None,
                province=rec.province if rec else None,
                manual_verify_url=rec.manual_verify_url if rec else None,
            )
        )

    return LineageResponse(
        docket_id=d.id,
        case_name=d.case_name,
        source=source,
        source_display=meta.get("display_name", source),
        source_kind=meta.get("kind", "unknown"),
        court_id=d.court.courtlistener_id if d.court else None,
        court_name=d.court.full_name if d.court else None,
        docket_number=d.docket_number,
        absolute_url=d.absolute_url,
        ingested_at=d.created_at,
        china_signal_reasons=(d.china_signal.reasons or []) if d.china_signal else [],
        china_confidence=d.china_signal.confidence if d.china_signal else None,
        risk_factors=(d.risk_score.factors or []) if d.risk_score else None,
        parties=parties,
    )


LOG_PATH_CANDIDATES = [
    os.environ.get("RADAR_LOG_FILE"),
    "/tmp/radar-backend.log",
    r"C:\Users\44245\AppData\Local\Temp\radar-backend.log",
]


def _resolve_log_path() -> str | None:
    for p in LOG_PATH_CANDIDATES:
        if p and os.path.isfile(p):
            return p
    return None


@router.get("/logs")
async def logs_stream(tail: int = Query(default=80, ge=10, le=500)):
    """Server-Sent-Events endpoint: streams appended lines from the backend
    log file. Used by the /pipeline page's "抓取日志" live pane. If no log
    file is configured, sends a single 'no log' message and closes."""
    path = _resolve_log_path()

    async def gen():
        if not path:
            yield f"event: info\ndata: {{\"msg\": \"no log file at any candidate; set RADAR_LOG_FILE\"}}\n\n"
            return
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            # rewind ~tail lines' worth
            back = min(size, tail * 200)
            fh.seek(max(0, size - back))
            fh.readline()  # discard partial first line
            for line in fh:
                yield f"data: {line.rstrip()}\n\n"
            # then tail forever (well, 5 min hard cap so browser reconnects)
            deadline = asyncio.get_event_loop().time() + 300
            while asyncio.get_event_loop().time() < deadline:
                line = fh.readline()
                if not line:
                    await asyncio.sleep(0.5)
                    continue
                yield f"data: {line.rstrip()}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")
