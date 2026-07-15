"""Seed a fresh dev DB with demo data:
  1. run full pipeline (samples path) → 5 dockets scored + enriched
  2. create demo user (demo@radar.local / demo1234)
  3. add 2 watchlist keywords likely to hit the samples
  4. seed 3 partner law firms
  5. dispatch → creates alerts + prints console emails

Idempotent: safe to run repeatedly.
"""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND))

from app.db import SessionLocal  # noqa: E402
from app.enrich.run_enrich import enrich_all  # noqa: E402
from app.ingest.courtlistener import ingest_samples  # noqa: E402
from app.models import LawFirm, User, Watchlist  # noqa: E402
from app.notify.dispatch import scan_and_dispatch  # noqa: E402
from app.scoring.run_scoring import score_all  # noqa: E402
from app.security import hash_password  # noqa: E402

DEMO_EMAIL = "demo@radar.local"
DEMO_PASSWORD = "demo1234"


def main() -> None:
    ingest_samples()
    enrich_all(reset=True)
    score_all()

    db = SessionLocal()
    try:
        user = db.query(User).filter_by(email=DEMO_EMAIL).one_or_none()
        if not user:
            user = User(
                email=DEMO_EMAIL,
                hashed_password=hash_password(DEMO_PASSWORD),
                display_name="Demo PM",
            )
            db.add(user)
            db.flush()
            print(f"created demo user: {DEMO_EMAIL} / {DEMO_PASSWORD}")

        for label, kw in [("跨境电商监控", "Shenzhen"), ("光伏出海", "Zhejiang")]:
            exists = db.query(Watchlist).filter_by(user_id=user.id, keyword=kw).one_or_none()
            if not exists:
                db.add(Watchlist(user_id=user.id, label=label, keyword=kw))

        for name, region, specs in [
            ("Silk Road Legal (LLP)", "BOTH", ["IP", "承认与执行", "Schedule A defense"]),
            ("Yellow River Cross-Border Partners", "CN", ["国内执行抗辩", "海牙送达"]),
            ("Pacific Rim IP Group", "US", ["Trademark", "Copyright", "Patent"]),
        ]:
            exists = db.query(LawFirm).filter_by(name=name).one_or_none()
            if not exists:
                db.add(LawFirm(name=name, region=region, specialties=specs))

        db.commit()
    finally:
        db.close()

    counts = scan_and_dispatch()
    print(f"dispatch counts: {counts}")
    print(f"\n[OK] Seed done. Login at http://localhost:5173/login as {DEMO_EMAIL} / {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
