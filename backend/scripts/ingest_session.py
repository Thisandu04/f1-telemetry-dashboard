import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import close_client
from app.ingest import ingest_session


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest one session into MongoDB.")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--race", required=True, help='Full event name, e.g. "Italian Grand Prix"')
    parser.add_argument("--session", default="Qualifying", help='"Qualifying" or "Race"')
    parser.add_argument("--drivers", nargs="*", help="Optional codes. Default: every driver.")
    parser.add_argument("--dry-run", action="store_true", help="Process everything but do not write.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        summary = ingest_session(args.year, args.race, args.session, args.drivers, args.dry_run)
    finally:
        close_client()

    print("\n--- Ingestion summary ---")
    for key, value in summary.items():
        print(f"{key}: {value}")
    if summary["problems"]:
        print("\nSome drivers were skipped (see 'problems' above).")


if __name__ == "__main__":
    main()