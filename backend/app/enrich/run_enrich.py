"""CLI: enrich all dockets in DB with china_signal."""
from __future__ import annotations

import argparse
import logging

from sqlalchemy.orm import Session, selectinload

from app.db import SessionLocal
from app.enrich.china_detector import score_docket
from app.models import ChinaSignal, Docket


def enrich_all(reset: bool = False, session: Session | None = None) -> dict[str, int]:
    counts = {"scanned": 0, "china_hits": 0, "written": 0}
    db = session or SessionLocal()
    own_session = session is None
    try:
        q = db.query(Docket).options(selectinload(Docket.parties))
        for docket in q.all():
            counts["scanned"] += 1
            parties = [{"name": p.name, "party_type": p.party_type} for p in docket.parties]
            signal = score_docket(parties, case_name=docket.case_name)

            existing = db.query(ChinaSignal).filter_by(docket_id=docket.id).one_or_none()
            if existing and not reset:
                existing.is_china = signal["is_china"]
                existing.confidence = signal["confidence"]
                existing.matched_parties = signal["matched_parties"]
                existing.reasons = signal["reasons"]
            else:
                if existing:
                    db.delete(existing)
                    db.flush()
                db.add(
                    ChinaSignal(
                        docket_id=docket.id,
                        is_china=signal["is_china"],
                        confidence=signal["confidence"],
                        matched_parties=signal["matched_parties"],
                        reasons=signal["reasons"],
                    )
                )
            if signal["is_china"]:
                counts["china_hits"] += 1
            counts["written"] += 1
        db.commit()
    finally:
        if own_session:
            db.close()
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Enrich dockets with China detection")
    parser.add_argument("--reset", action="store_true", help="rewrite existing signals")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO)
    counts = enrich_all(reset=args.reset)
    print(f"Enrich done: {counts}")


if __name__ == "__main__":
    main()
