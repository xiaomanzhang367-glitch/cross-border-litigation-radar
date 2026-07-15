"""Pipeline orchestrator: ingest → enrich → score → dispatch.

Modes:
  run-once     — execute one full pass (blocking; prints counts)
  serve        — start APScheduler; run pipeline every 6h in background
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import signal
import time

from apscheduler.schedulers.background import BackgroundScheduler

from app.enrich.run_enrich import enrich_all
from app.ingest.courtlistener import run_ingest
from app.ingest.state_courts import ingest_all as ingest_state_courts
from app.notify.dispatch import scan_and_dispatch
from app.scoring.run_scoring import score_all

logger = logging.getLogger(__name__)


def run_pipeline(days: int = 7, limit: int = 100, force_samples: bool = False) -> dict:
    """One full pass. Returns aggregate counts from each stage."""
    logger.info("Pipeline start (days=%d limit=%d samples=%s)", days, limit, force_samples)
    ingest_counts = asyncio.run(
        run_ingest(days=days, limit=limit, fetch_parties=True, force_samples=force_samples)
    )
    state_counts = ingest_state_courts()
    enrich_counts = enrich_all(reset=True)
    score_counts = score_all()
    dispatch_counts = scan_and_dispatch()
    out = {
        "ingest_federal": ingest_counts,
        "ingest_state": state_counts,
        "enrich": enrich_counts,
        "score": score_counts,
        "dispatch": dispatch_counts,
    }
    logger.info("Pipeline done: %s", out)
    return out


def serve(interval_hours: int = 6, days: int = 7, limit: int = 100) -> None:
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        run_pipeline,
        trigger="interval",
        hours=interval_hours,
        kwargs={"days": days, "limit": limit},
        next_run_time=None,
    )
    scheduler.start()
    logger.info("Scheduler started; interval=%dh", interval_hours)
    # kick off immediately
    run_pipeline(days=days, limit=limit)

    stop = {"flag": False}

    def _handler(_sig, _frame):
        stop["flag"] = True
        logger.info("Received shutdown signal")

    signal.signal(signal.SIGINT, _handler)
    try:
        while not stop["flag"]:
            time.sleep(1)
    finally:
        scheduler.shutdown()


def main() -> None:
    parser = argparse.ArgumentParser(description="Radar pipeline orchestrator")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_once = sub.add_parser("run-once", help="run a single pipeline pass")
    p_once.add_argument("--days", type=int, default=7)
    p_once.add_argument("--limit", type=int, default=100)
    p_once.add_argument("--samples", action="store_true", help="force sample data path")

    p_serve = sub.add_parser("serve", help="start scheduler daemon")
    p_serve.add_argument("--interval-hours", type=int, default=6)
    p_serve.add_argument("--days", type=int, default=7)
    p_serve.add_argument("--limit", type=int, default=100)

    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s | %(message)s",
    )

    if args.cmd == "run-once":
        out = run_pipeline(days=args.days, limit=args.limit, force_samples=args.samples)
        print(out)
    elif args.cmd == "serve":
        serve(interval_hours=args.interval_hours, days=args.days, limit=args.limit)


if __name__ == "__main__":
    main()
