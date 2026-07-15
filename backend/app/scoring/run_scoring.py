"""CLI: score all dockets in DB."""
from __future__ import annotations

import argparse
import logging

from sqlalchemy.orm import Session, selectinload

from app.db import SessionLocal
from app.models import ChinaSignal, Docket, RiskScore
from app.scoring.risk import score_docket_risk


def score_all(session: Session | None = None) -> dict[str, int]:
    counts = {"scanned": 0, "tiers": {"LOW": 0, "MID": 0, "HIGH": 0, "CRITICAL": 0}}
    db = session or SessionLocal()
    own_session = session is None
    try:
        q = db.query(Docket).options(selectinload(Docket.parties), selectinload(Docket.court))
        for docket in q.all():
            counts["scanned"] += 1
            defendants = [p for p in docket.parties if (p.party_type or "").lower().startswith("defendant")]
            cs = db.query(ChinaSignal).filter_by(docket_id=docket.id).one_or_none()
            china_conf = cs.confidence if cs else 0.0
            court_cl_id = docket.court.courtlistener_id if docket.court else None
            result = score_docket_risk(
                date_filed=docket.date_filed,
                nature_of_suit=docket.nature_of_suit,
                cause=docket.cause,
                case_name=docket.case_name,
                court_cl_id=court_cl_id,
                china_confidence=china_conf,
                defendant_count=len(defendants),
            )
            existing = db.query(RiskScore).filter_by(docket_id=docket.id).one_or_none()
            if existing:
                existing.score = result.score
                existing.tier = result.tier
                existing.factors = result.factors
                existing.answer_deadline = result.answer_deadline
            else:
                db.add(
                    RiskScore(
                        docket_id=docket.id,
                        score=result.score,
                        tier=result.tier,
                        factors=result.factors,
                        answer_deadline=result.answer_deadline,
                    )
                )
            counts["tiers"][result.tier] += 1
        db.commit()
    finally:
        if own_session:
            db.close()
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Score dockets")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO)
    counts = score_all()
    print(f"Scored: {counts}")


if __name__ == "__main__":
    main()
