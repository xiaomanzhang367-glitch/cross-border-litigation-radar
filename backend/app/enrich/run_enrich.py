"""CLI: enrich all dockets in DB with china_signal."""
from __future__ import annotations

import argparse
import logging

from sqlalchemy.orm import Session, selectinload

from app.db import SessionLocal
from app.enrich.china_detector import score_docket
from app.enrich.uscc_lookup import lookup_china_entity
from app.models import ChinaSignal, Docket, Party, UsccRecord


def _upsert_uscc(db: Session, party: Party, result) -> UsccRecord:
    existing = db.query(UsccRecord).filter_by(party_id=party.id).one_or_none()
    fields = result.to_dict()
    fields.pop("query_name", None)
    fields.pop("fetched_at", None)
    if existing:
        for k, v in fields.items():
            setattr(existing, k, v)
        row = existing
    else:
        row = UsccRecord(party_id=party.id, query_name=result.query_name, **fields)
        db.add(row)
    db.flush()
    return row


def enrich_all(
    reset: bool = False,
    session: Session | None = None,
    do_uscc: bool = True,
) -> dict[str, int]:
    counts = {"scanned": 0, "china_hits": 0, "written": 0, "uscc_hits": 0}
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
                if do_uscc:
                    # 对被判为中国被告的 defendant 逐个反查
                    for p in docket.parties:
                        if not (p.party_type or "").lower().startswith("defendant"):
                            continue
                        # 只查已被识别为中国被告的
                        if not any(
                            mp.get("name") == p.name for mp in (signal.get("matched_parties") or [])
                        ):
                            continue
                        result = lookup_china_entity(p.name)
                        _upsert_uscc(db, p, result)
                        if result.matched:
                            counts["uscc_hits"] += 1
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
