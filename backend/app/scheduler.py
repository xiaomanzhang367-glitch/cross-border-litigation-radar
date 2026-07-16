"""Pipeline orchestrator: ingest → enrich → score → dispatch.

Modes:
  run-once     — execute one full pass (blocking; prints counts)
  serve        — start APScheduler; run pipeline every 6h in background

Each pass records a PipelineRun row and updates IngestSourceStatus per source,
so the /pipeline dashboard can render 24h timeline + live source cards.
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import signal
import time
import traceback

from apscheduler.schedulers.background import BackgroundScheduler

from app.enrich.run_enrich import enrich_all
from app.ingest.courtlistener import run_ingest
from app.ingest.state_courts import ingest_all as ingest_state_courts
from app.notify.dispatch import scan_and_dispatch
from app.scoring.run_scoring import score_all
from app.services.pipeline_status import finish_run, start_run, upsert_source

logger = logging.getLogger(__name__)


def _sum(d: dict) -> int:
    return sum(v for v in d.values() if isinstance(v, int))


def run_pipeline(
    days: int = 7,
    limit: int = 100,
    force_samples: bool = False,
    trigger: str = "manual",
) -> dict:
    """One full pass. Returns aggregate counts from each stage."""
    logger.info("Pipeline start (days=%d limit=%d samples=%s)", days, limit, force_samples)
    run_id = start_run(trigger=trigger, days=days, limit=limit, force_samples=force_samples)
    out: dict = {}
    try:
        try:
            ingest_counts = asyncio.run(
                run_ingest(days=days, limit=limit, fetch_parties=True, force_samples=force_samples)
            )
            used_samples = bool(ingest_counts.pop("_used_samples", False))
            upsert_source("courtlistener", ok=True, stats=ingest_counts, uses_samples=used_samples)
        except Exception as e:
            ingest_counts = {"error": str(e)}
            upsert_source("courtlistener", ok=False, error=str(e))
            logger.exception("CourtListener stage failed")

        try:
            state_counts = ingest_state_courts()
            total_ops = sum(v.get("opinions", 0) for v in state_counts.values())
            upsert_source(
                "juriscraper",
                ok=True,
                stats={"states": list(state_counts.keys()), "opinions": total_ops},
            )
        except Exception as e:
            state_counts = {"error": str(e)}
            upsert_source("juriscraper", ok=False, error=str(e))
            logger.exception("Juriscraper stage failed")

        try:
            enrich_counts = enrich_all(reset=True)
            upsert_source(
                "uscc_lookup",
                ok=True,
                stats={
                    "china_hits": enrich_counts.get("china_hits", 0),
                    "uscc_hits": enrich_counts.get("uscc_hits", 0),
                },
            )
            upsert_source("sec_edgar", ok=True, stats={"phase": "matcher-only"})
        except Exception as e:
            enrich_counts = {"error": str(e)}
            upsert_source("uscc_lookup", ok=False, error=str(e))
            logger.exception("Enrich stage failed")

        try:
            score_counts = score_all()
        except Exception as e:
            score_counts = {"error": str(e)}
            logger.exception("Score stage failed")
        try:
            dispatch_counts = scan_and_dispatch()
        except Exception as e:
            dispatch_counts = {"error": str(e)}
            logger.exception("Dispatch stage failed")

        out = {
            "ingest_federal": ingest_counts,
            "ingest_state": state_counts,
            "enrich": enrich_counts,
            "score": score_counts,
            "dispatch": dispatch_counts,
        }
        finish_run(run_id, counts=out, status="success")
        logger.info("Pipeline done: %s", out)
        return out
    except Exception as e:
        tb = traceback.format_exc()
        finish_run(run_id, counts=out, status="failed", error=f"{e}\n{tb}")
        raise


def serve(interval_hours: int = 6, days: int = 7, limit: int = 100) -> None:
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        run_pipeline,
        trigger="interval",
        hours=interval_hours,
        kwargs={"days": days, "limit": limit, "trigger": "scheduled"},
        next_run_time=None,
    )
    scheduler.start()
    logger.info("Scheduler started; interval=%dh", interval_hours)
    # kick off immediately
    run_pipeline(days=days, limit=limit, trigger="scheduled")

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
