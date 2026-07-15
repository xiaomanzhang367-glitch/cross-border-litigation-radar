"""CLI entrypoint: python -m app.ingest.run_courtlistener --days 7 --limit 50"""
from __future__ import annotations

import argparse
import asyncio
import logging

from app.ingest.courtlistener import run_ingest


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest recent CourtListener dockets")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--no-parties", action="store_true", help="skip fetching party details")
    parser.add_argument("--samples", action="store_true", help="force load bundled sample dockets")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s | %(message)s",
    )
    counts = asyncio.run(
        run_ingest(
            days=args.days,
            limit=args.limit,
            fetch_parties=not args.no_parties,
            force_samples=args.samples,
        )
    )
    print(f"Ingested: {counts}")


if __name__ == "__main__":
    main()
