"""Load a session, resample fastest-lap telemetry, store everything in MongoDB."""
from __future__ import annotations

import logging

from pymongo import ReplaceOne

from . import data_source
from .builders import (
    build_lap_docs,
    build_session_doc,
    build_telemetry_doc,
    compute_track_length,
    pick_fastest_laps,
)
from .db import ensure_indexes, get_db
from .resample import make_grid, resample_lap
from .schema import LAPS, SESSIONS, TELEMETRY, make_session_id

log = logging.getLogger(__name__)

DURATION_TOLERANCE_S = 1.0  # telemetry length vs official lap time


def ingest_session(
    year: int,
    race: str,
    session_type: str,
    drivers: list[str] | None = None,
    dry_run: bool = False,
    db=None,
) -> dict:
    """Ingest one session. Safe to re-run: documents are upserted by deterministic _id."""
    session_id = make_session_id(year, race, session_type)
    log.info("Loading %s", session_id)
    session = data_source.load_session(year, race, session_type)
    laps = data_source.get_laps(session)

    codes = sorted(laps["Driver"].unique())
    if drivers:
        wanted = [d.upper() for d in drivers]
        unknown = [d for d in wanted if d not in codes]
        if unknown:
            raise ValueError(f"Drivers not in this session: {unknown}. Available: {codes}")
        codes = wanted
    laps = laps[laps["Driver"].isin(codes)].reset_index(drop=True)
    fastest = pick_fastest_laps(laps)

    # Pass 1: download each driver's fastest-lap telemetry
    raw_telemetry, problems = {}, {}
    for code in codes:
        if code not in fastest:
            problems[code] = "no timed lap"
            continue
        try:
            raw_telemetry[code] = data_source.get_fastest_lap_telemetry(session, code)
            log.info("Loaded telemetry: %s (%d samples)", code, len(raw_telemetry[code]))
        except Exception as exc:  # keep going: one bad driver must not stop the session
            problems[code] = f"telemetry load failed: {exc}"

    if not raw_telemetry:
        raise RuntimeError(f"No telemetry could be loaded. Problems: {problems}")

    # One track length for the whole session: the median of all drivers' lap lengths
    lengths = [t["Distance"].iloc[-1] - t["Distance"].iloc[0] for t in raw_telemetry.values()]
    track_length = compute_track_length(lengths)
    grid = make_grid(track_length)
    log.info("Track length %.1f m, grid of %d points", track_length, len(grid))

    # Pass 2: resample onto the shared grid
    telemetry_docs = []
    for code, raw in raw_telemetry.items():
        info = fastest[code]
        try:
            resampled = resample_lap(raw, track_length, grid)
        except ValueError as exc:
            problems[code] = f"resample failed: {exc}"
            continue

        duration = float(raw["TimeSeconds"].iloc[-1] - raw["TimeSeconds"].iloc[0])
        if abs(duration - info["lap_time_s"]) > DURATION_TOLERANCE_S:
            log.warning(
                "%s: telemetry lasts %.2f s but fastest lap is %.2f s. "
                "The telemetry may belong to a different lap.",
                code, duration, info["lap_time_s"],
            )
        telemetry_docs.append(
            build_telemetry_doc(session_id, code, info["lap_number"], info["lap_time_s"], duration, resampled)
        )

    ok = {doc["driver"] for doc in telemetry_docs}
    driver_info = data_source.get_driver_info(session, codes)
    for entry in driver_info:
        entry["has_telemetry"] = entry["code"] in ok

    lap_docs = build_lap_docs(laps, session_id, fastest, with_telemetry=ok)
    session_doc = build_session_doc(
        session_id, year, race, session_type, track_length, grid, driver_info
    )

    summary = {
        "session_id": session_id,
        "track_length_m": round(track_length, 1),
        "drivers_with_telemetry": sorted(ok),
        "laps": len(lap_docs),
        "telemetry_docs": len(telemetry_docs),
        "problems": problems,
        "stored": False,
    }
    if dry_run:
        return summary

    db = db if db is not None else get_db()
    ensure_indexes(db)
    # Session document last: if anything fails halfway, the session never looks complete
    if telemetry_docs:
        db[TELEMETRY].bulk_write([ReplaceOne({"_id": d["_id"]}, d, upsert=True) for d in telemetry_docs])
    if lap_docs:
        db[LAPS].bulk_write([ReplaceOne({"_id": d["_id"]}, d, upsert=True) for d in lap_docs])
    db[SESSIONS].replace_one({"_id": session_id}, session_doc, upsert=True)
    summary["stored"] = True
    return summary