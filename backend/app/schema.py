"""Collection names and deterministic document IDs.

Same inputs always give the same _id, so re-ingesting a session updates
documents instead of creating duplicates.
"""
from __future__ import annotations

import re

SESSIONS = "sessions"
LAPS = "laps"
TELEMETRY = "telemetry"


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def make_session_id(year: int, race: str, session_type: str) -> str:
    return f"{int(year)}-{slugify(race)}-{slugify(session_type)}"


def make_lap_id(session_id: str, driver: str, lap_number: int) -> str:
    """Used for both the laps and telemetry collections (they are separate collections)."""
    return f"{session_id}:{driver.upper()}:{int(lap_number)}"