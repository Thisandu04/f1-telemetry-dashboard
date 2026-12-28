from fastapi import APIRouter, Depends, HTTPException, Query

from ..models import Driver, Lap, SessionSummary
from ..schema import LAPS, SESSIONS
from .deps import get_db

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


async def _get_session_or_404(db, session_id: str, projection: dict | None = None) -> dict:
    session = await db[SESSIONS].find_one({"_id": session_id}, projection)
    if session is None:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found")
    return session


@router.get("", response_model=list[SessionSummary])
async def list_sessions(year: int | None = None, db=Depends(get_db)):
    query = {} if year is None else {"year": year}
    # Leave out the large distance array and driver list
    cursor = db[SESSIONS].find(query, {"distance_m": 0, "drivers": 0})
    docs = await cursor.sort([("year", -1), ("race", 1), ("session_type", 1)]).to_list()
    return [{**doc, "id": doc["_id"]} for doc in docs]


@router.get("/{session_id}/drivers", response_model=list[Driver])
async def list_drivers(session_id: str, db=Depends(get_db)):
    session = await _get_session_or_404(db, session_id, {"drivers": 1})
    return sorted(session["drivers"], key=lambda d: d["code"])


@router.get("/{session_id}/laps", response_model=list[Lap])
async def list_laps(
    session_id: str,
    driver: list[str] | None = Query(default=None, description="Repeat for several drivers"),
    db=Depends(get_db),
):
    await _get_session_or_404(db, session_id, {"_id": 1})
    query: dict = {"session_id": session_id}
    if driver:
        query["driver"] = {"$in": [code.upper() for code in driver]}
    cursor = db[LAPS].find(query)
    return await cursor.sort([("driver", 1), ("lap_number", 1)]).to_list()