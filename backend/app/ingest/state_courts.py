"""Juriscraper 州法院接入 (CA / NY / TX / FL).

Juriscraper 提供的是各州法院**judicial opinions** (判决书) 抓取，
不是 dockets 立案。对我们的产品有两层价值:
  1. 覆盖不受 CourtListener 联邦聚合的州最高法/上诉法院判决
  2. 【承认执行抗辩闭环, PRD §15】判决数据是追缺席判决的主渠道

模块设计:
  · 每个 state 对应 juriscraper.opinions.united_states.state.<mod> Site
  · Site.parse() 返回 5 个并行 list; 我们把每个 opinion 转成一条 Docket 记录
    (court.jurisdiction='ST', docket 打标 source_type='opinion')
  · 走既有 enrich → score → alert pipeline (中国被告识别对判决同样重要)

被禁止的做法: 修改 Juriscraper 内部 (它是 Free Law Project 官方开源, 自己 fork
一次就永远追不上上游更新). 我们只做 caller.
"""
from __future__ import annotations

import argparse
import asyncio
import importlib
import inspect
import logging
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.ingest.courtlistener import upsert_court, upsert_docket, upsert_parties
from app.models import Docket

logger = logging.getLogger(__name__)

# state courtlistener_id -> (juriscraper module path, human name, jurisdiction code)
STATE_SITES: dict[str, tuple[str, str, str]] = {
    "cal": (
        "juriscraper.opinions.united_states.state.cal",
        "Supreme Court of California",
        "S",  # State supreme
    ),
    "ny": (
        "juriscraper.opinions.united_states.state.ny",
        "New York Court of Appeals",
        "S",
    ),
    "tex": (
        "juriscraper.opinions.united_states.state.tex",
        "Supreme Court of Texas",
        "S",
    ),
    "fla": (
        "juriscraper.opinions.united_states.state.fla",
        "Supreme Court of Florida",
        "S",
    ),
}


def _fake_party_from_case_name(name: str) -> list[dict[str, Any]]:
    """Judicial-opinion listings don't come with party rows separately;
    parse `A v. B` case name to synthesize plaintiff/defendant pair so downstream
    china detector still has something to work with."""
    if not name or " v. " not in name:
        return []
    parts = name.split(" v. ", 1)
    if len(parts) != 2:
        return []
    plaintiff, defendant = parts[0].strip(", "), parts[1].strip(", ")
    return [
        {"name": plaintiff, "party_types": [{"name": "Plaintiff"}]},
        {"name": defendant, "party_types": [{"name": "Defendant"}]},
    ]


def _fetch_state(state_id: str) -> list[dict[str, Any]]:
    """Load Juriscraper Site for the given state and return a list of
    normalized opinion dicts (docket-shaped so upsert_docket accepts them)."""
    mod_path, court_name, _ = STATE_SITES[state_id]
    mod = importlib.import_module(mod_path)
    site = mod.Site()
    result = site.parse()
    # Recent Juriscraper versions turned Site.parse into a coroutine
    if inspect.iscoroutine(result):
        asyncio.run(result)
    n = min(
        len(site.case_names),
        len(site.case_dates),
        len(site.docket_numbers) if site.docket_numbers else len(site.case_names),
    )
    out: list[dict[str, Any]] = []
    for i in range(n):
        case_name = site.case_names[i]
        case_date = site.case_dates[i]
        if isinstance(case_date, date):
            date_str = case_date.isoformat()
        else:
            date_str = str(case_date) if case_date else None
        docket_number = (
            site.docket_numbers[i] if site.docket_numbers and i < len(site.docket_numbers) else None
        )
        download_url = (
            site.download_urls[i] if site.download_urls and i < len(site.download_urls) else None
        )
        out.append(
            {
                # negative synthetic ID so we can distinguish from CourtListener
                # dockets whose id is a positive int
                "id": -(hash((state_id, docket_number or case_name, date_str)) & 0x7FFFFFFF),
                "court": state_id,
                "docket_number": docket_number,
                "case_name": case_name,
                "case_name_short": None,
                "nature_of_suit": None,
                "cause": None,
                "date_filed": date_str,
                "absolute_url": download_url,
                "assigned_to_str": None,
                "pacer_case_id": None,
                "_sample_parties": _fake_party_from_case_name(case_name),
                "_source_type": "opinion",
            }
        )
    return out


def ingest_state(state_id: str, session: Session | None = None) -> dict[str, int]:
    counts = {"opinions": 0, "parties": 0}
    if state_id not in STATE_SITES:
        raise ValueError(f"unknown state '{state_id}', known: {list(STATE_SITES)}")
    mod_path, court_name, jurisdiction = STATE_SITES[state_id]

    try:
        opinions = _fetch_state(state_id)
    except Exception as e:
        logger.error("Juriscraper %s failed: %s", state_id, e)
        return counts

    db = session or SessionLocal()
    own = session is None
    try:
        # register court
        upsert_court(
            db,
            {
                "id": state_id,
                "full_name": court_name,
                "jurisdiction": jurisdiction,
                "citation_string": state_id.upper(),
            },
        )
        for op in opinions:
            parties = op.pop("_sample_parties", [])
            op.pop("_source_type", None)
            docket_row = upsert_docket(db, op)
            counts["opinions"] += 1
            counts["parties"] += upsert_parties(db, docket_row, parties)
        db.commit()
    finally:
        if own:
            db.close()
    logger.info("Juriscraper %s → %d opinions, %d parties", state_id, counts["opinions"], counts["parties"])
    return counts


def ingest_all(states: tuple[str, ...] = ("cal", "ny", "tex", "fla")) -> dict[str, dict[str, int]]:
    return {s: ingest_state(s) for s in states}


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest state-court opinions via Juriscraper")
    parser.add_argument("--state", choices=list(STATE_SITES) + ["all"], default="all")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO)
    if args.state == "all":
        out = ingest_all()
    else:
        out = {args.state: ingest_state(args.state)}
    print(f"State ingest: {out}")


if __name__ == "__main__":
    main()
