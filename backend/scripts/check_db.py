import sys
from pathlib import Path

# Let this script import the app package (run from the backend folder)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pymongo.errors import OperationFailure, ServerSelectionTimeoutError

from app.config import get_settings
from app.db import close_client, ensure_indexes, get_db, ping
from app.schema import LAPS, SESSIONS, TELEMETRY


def main() -> None:
    settings = get_settings()
    print(f"Database name: {settings.mongodb_db}")  # the URI itself is never printed

    try:
        ping()
    except ServerSelectionTimeoutError:
        raise SystemExit(
            "\nCould not reach MongoDB. Check:\n"
            "  1. Atlas > Network Access: is your current IP address allowed?\n"
            "  2. Is MONGODB_URI in backend/.env correct (password filled in)?\n"
            "  3. For Docker: is the container running?"
        )
    except OperationFailure as exc:
        raise SystemExit(f"\nConnected, but authentication failed: {exc}\nCheck the user and password.")
    print("Ping OK: connected to MongoDB")

    db = get_db()
    ensure_indexes(db)
    print("Indexes ensured")

    # Write, read and delete one test document to prove permissions work
    test_id = "healthcheck"
    db["_healthcheck"].replace_one({"_id": test_id}, {"_id": test_id, "ok": True}, upsert=True)
    found = db["_healthcheck"].find_one({"_id": test_id})
    db["_healthcheck"].delete_one({"_id": test_id})
    print(f"Write/read/delete test: {'OK' if found and found['ok'] else 'FAILED'}")

    print("\nIndexes per collection:")
    for name in (SESSIONS, LAPS, TELEMETRY):
        print(f"  {name}: {sorted(db[name].index_information().keys())}")

    close_client()


if __name__ == "__main__":
    main()