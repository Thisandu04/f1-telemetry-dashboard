"""MongoDB connection and index setup (synchronous PyMongo, used by ingestion)."""
from __future__ import annotations

from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

from .config import get_settings
from .schema import LAPS, SESSIONS, TELEMETRY

_client: MongoClient | None = None


def get_client() -> MongoClient:
    """One shared client per process (PyMongo manages its own connection pool)."""
    global _client
    if _client is None:
        settings = get_settings()
        _client = MongoClient(
            settings.mongodb_uri,
            serverSelectionTimeoutMS=5000,  # fail fast instead of hanging
            appname="f1-telemetry-dashboard",
        )
    return _client


def get_db() -> Database:
    return get_client()[get_settings().mongodb_db]


def ping() -> None:
    """Raises if the database cannot be reached."""
    get_client().admin.command("ping")


def ensure_indexes(db: Database | None = None) -> None:
    """Safe to call repeatedly: creating an index that exists is a no-op.

    _id is indexed automatically, so these cover the other lookups we need.
    """
    db = db if db is not None else get_db()
    db[SESSIONS].create_index(
        [("year", ASCENDING), ("session_type", ASCENDING)], name="year_session_type"
    )
    db[LAPS].create_index(
        [("session_id", ASCENDING), ("driver", ASCENDING)], name="session_driver"
    )
    db[TELEMETRY].create_index(
        [("session_id", ASCENDING), ("driver", ASCENDING)], name="session_driver"
    )


def close_client() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None