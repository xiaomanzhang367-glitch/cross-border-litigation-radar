"""Persistence helpers for the /pipeline data-engine dashboard.

Two responsibilities:
  · record_run(...) — write a PipelineRun row per pipeline pass, so /pipeline
    can render a 24h timeline.
  · upsert_source(...) — after each stage in the pipeline, update the
    IngestSourceStatus row for that source (live vs sample, last error,
    counts). The frontend polls /api/pipeline/status to render 4 source cards.

The 4 canonical sources:
  courtlistener  — federal PACER aggregator (v4 REST). Falls back to bundled
                   samples when the token is missing / expired.
  juriscraper    — state supreme courts (CA/NY/TX/FL) via Free Law Project
                   opinion scrapers.
  sec_edgar      — 中概股 registrants via cgi-bin/browse-edgar Atom feed.
  uscc_lookup    — 工商反查 (Tianyancha/GSXT/seed dict). Per-party, on-demand.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import ChinaRelatedCompany, IngestSourceStatus, PipelineRun, UsccRecord


SOURCES = {
    "courtlistener": {
        "display_name": "CourtListener (Federal PACER)",
        "kind": "api",
        "homepage": "https://www.courtlistener.com/api/rest/v4/",
    },
    "juriscraper": {
        "display_name": "Juriscraper 州法院判决",
        "kind": "scraper",
        "homepage": "https://free.law/projects/juriscraper",
    },
    "sec_edgar": {
        "display_name": "SEC EDGAR 中概股名单",
        "kind": "registry",
        "homepage": "https://www.sec.gov/edgar",
    },
    "uscc_lookup": {
        "display_name": "工商反查 (GSXT / 天眼查 / 种子字典)",
        "kind": "registry",
        "homepage": "https://www.gsxt.gov.cn/",
    },
}


def _get_or_create(db: Session, source: str) -> IngestSourceStatus:
    row = db.query(IngestSourceStatus).filter_by(source=source).one_or_none()
    if row is None:
        meta = SOURCES.get(source, {})
        row = IngestSourceStatus(
            source=source,
            display_name=meta.get("display_name", source),
            kind=meta.get("kind", "unknown"),
            homepage=meta.get("homepage"),
        )
        db.add(row)
        db.flush()
    return row


def upsert_source(
    source: str,
    *,
    ok: bool,
    stats: dict[str, Any] | None = None,
    uses_samples: bool = False,
    error: str | None = None,
    session: Session | None = None,
) -> None:
    """Called by each ingest stage after it runs. `stats` is a small JSON blob
    the UI renders as-is (e.g. {"dockets": 47, "parties": 72}).

    Uses its own short-lived session by default; SQLite only allows one writer
    at a time, so holding a long-running session here would deadlock the
    pipeline stages that are trying to insert rows in parallel."""
    db = session or SessionLocal()
    own = session is None
    try:
        row = _get_or_create(db, source)
        row.uses_samples = uses_samples
        now = datetime.utcnow()
        if ok:
            row.is_live = not uses_samples
            row.last_success_at = now
            row.last_error = None
            row.last_stats = stats or {}
        else:
            row.is_live = False
            row.last_error_at = now
            row.last_error = (error or "unknown")[:500]
        if source == "sec_edgar":
            row.total_records = db.query(ChinaRelatedCompany).count()
        elif source == "uscc_lookup":
            row.total_records = db.query(UsccRecord).filter(UsccRecord.matched.is_(True)).count()
        elif source == "courtlistener":
            from app.models import Docket

            row.total_records = db.query(Docket).filter(Docket.courtlistener_id.isnot(None)).count()
        elif source == "juriscraper":
            from app.models import Docket

            row.total_records = db.query(Docket).filter(Docket.courtlistener_id.is_(None)).count()
        db.commit()
    finally:
        if own:
            db.close()


def start_run(
    trigger: str = "manual",
    days: int | None = None,
    limit: int | None = None,
    force_samples: bool = False,
    session: Session | None = None,
) -> int:
    """Insert a running PipelineRun row and return its id."""
    db = session or SessionLocal()
    own = session is None
    try:
        run = PipelineRun(
            started_at=datetime.utcnow(),
            status="running",
            trigger=trigger,
            days=days,
            limit_=limit,
            force_samples=force_samples,
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        return run.id
    finally:
        if own:
            db.close()


def finish_run(
    run_id: int,
    counts: dict[str, Any],
    status: str = "success",
    error: str | None = None,
    session: Session | None = None,
) -> None:
    db = session or SessionLocal()
    own = session is None
    try:
        run = db.query(PipelineRun).filter_by(id=run_id).one_or_none()
        if run is None:
            return
        run.finished_at = datetime.utcnow()
        run.status = status
        run.counts = counts
        if error:
            run.error = error[:2000]
        db.commit()
    finally:
        if own:
            db.close()
