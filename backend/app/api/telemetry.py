from fastapi import APIRouter, Depends, HTTPException

from ..analysis.compare import compare_laps, sector_ends
from ..models import CompareResponse, TelemetryResponse
from ..schema import LAPS, SESSIONS, TELEMETRY
from .deps import get_db

router = APIRouter(prefix="/api/sessions", tags=["telemetry"])


async def _load_session(db, session_id: str) -> dict:
    session = await db[SESSIONS].find_one({"_id": session_id})
    if session is None:
        raise HTTPException(404, f"Session '{session_id}' not found")
    return session


async def _load_driver(db, session: dict, code: str) -> dict:
    code = code.upper()
    doc = await db[TELEMETRY].find_one({"session_id": session["_id"], "driver": code})
    if doc is None:
        available = sorted(d["code"] for d in session["drivers"] if d.get("has_telemetry"))
        raise HTTPException(404, f"No telemetry for '{code}'. Available: {available}")

    info = next((d for d in session["drivers"] if d["code"] == code), {})
    lap = await db[LAPS].find_one({"_id": doc["_id"]}) or {}
    return {
        "code": code,
        "team": info.get("team"),
        "team_color": info.get("team_color"),
        "lap_number": doc["lap_number"],
        "lap_time_s": doc.get("lap_time_s"),
        "s1_s": lap.get("s1_s"),
        "s2_s": lap.get("s2_s"),
        "s3_s": lap.get("s3_s"),
        "channels": doc["channels"],
    }


@router.get("/{session_id}/telemetry", response_model=TelemetryResponse)
async def get_telemetry(session_id: str, driver: str, db=Depends(get_db)):
    session = await _load_session(db, session_id)
    return {
        "session_id": session_id,
        "distance_m": session["distance_m"],
        "driver": await _load_driver(db, session, driver),
    }


@router.get("/{session_id}/compare", response_model=CompareResponse)
async def compare(session_id: str, d1: str, d2: str, db=Depends(get_db)):
    if d1.upper() == d2.upper():
        raise HTTPException(400, "Choose two different drivers")
    session = await _load_session(db, session_id)
    a = await _load_driver(db, session, d1)
    b = await _load_driver(db, session, d2)
    distance = session["distance_m"]

    gap = None
    if a["lap_time_s"] is not None and b["lap_time_s"] is not None:
        gap = round(b["lap_time_s"] - a["lap_time_s"], 3)

    return {
        "session_id": session_id,
        "distance_m": distance,
        "drivers": [a, b],
        "sector_ends_m": sector_ends(distance, a["channels"]["time_s"], a["s1_s"], a["s2_s"]),
        "official_gap_s": gap,
        **compare_laps(distance, a["channels"], b["channels"]),
    }