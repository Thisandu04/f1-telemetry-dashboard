"""Pure functions that turn tables into MongoDB documents. No I/O here."""
from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd

from .schema import make_lap_id
from .serialize import rounded_list, to_native

# resampled column -> (key in the document, decimals; None means integer channel)
CHANNEL_MAP = {
    "TimeSeconds": ("time_s", 3),
    "Speed": ("speed", 2),
    "Throttle": ("throttle", 1),
    "Brake": ("brake", None),
    "Gear": ("gear", None),
    "RPM": ("rpm", 0),
    "DRS": ("drs", None),
    "X": ("x", 1),
    "Y": ("y", 1),
}


def compute_track_length(lap_lengths: list[float]) -> float:
    """Median lap length: robust against one odd lap."""
    if not lap_lengths:
        raise ValueError("No lap lengths to compute a track length from.")
    return float(np.median(lap_lengths))


def pick_fastest_laps(laps: pd.DataFrame) -> dict[str, dict]:
    """{driver: {"lap_number": int, "lap_time_s": float}} using each driver's quickest timed lap."""
    valid = laps.dropna(subset=["LapSeconds"])
    result = {}
    for driver, group in valid.groupby("Driver"):
        best = group.loc[group["LapSeconds"].idxmin()]
        result[str(driver)] = {
            "lap_number": int(best["LapNumber"]),
            "lap_time_s": float(best["LapSeconds"]),
        }
    return result


def build_lap_docs(
    laps: pd.DataFrame, session_id: str, fastest: dict[str, dict], with_telemetry: set[str]
) -> list[dict]:
    docs = []
    for row in laps.to_dict("records"):
        driver = row["Driver"]
        number = int(row["LapNumber"])
        is_fastest = fastest.get(driver, {}).get("lap_number") == number
        doc = {
            "_id": make_lap_id(session_id, driver, number),
            "session_id": session_id,
            "driver": driver,
            "lap_number": number,
            "lap_time_s": to_native(row["LapSeconds"]),
            "s1_s": to_native(row["S1"]),
            "s2_s": to_native(row["S2"]),
            "s3_s": to_native(row["S3"]),
            "is_fastest": is_fastest,
            "has_telemetry": is_fastest and driver in with_telemetry,
        }
        for source, key in (("Compound", "compound"), ("TyreLife", "tyre_life"), ("Stint", "stint")):
            if source in row:
                doc[key] = to_native(row[source])
        docs.append(doc)
    return docs


def channels_from_resampled(resampled: pd.DataFrame) -> dict[str, list]:
    channels = {}
    for column, (key, decimals) in CHANNEL_MAP.items():
        if column not in resampled.columns:
            continue
        values = resampled[column].to_numpy()
        if decimals is None:
            channels[key] = [int(v) for v in values]
        else:
            channels[key] = rounded_list(values, decimals)
    return channels


def build_telemetry_doc(
    session_id: str,
    driver: str,
    lap_number: int,
    lap_time_s: float | None,
    duration_s: float,
    resampled: pd.DataFrame,
) -> dict:
    return {
        "_id": make_lap_id(session_id, driver, lap_number),
        "session_id": session_id,
        "driver": driver,
        "lap_number": int(lap_number),
        "lap_time_s": to_native(lap_time_s),
        "duration_s": round(float(duration_s), 3),
        "distance_scale": round(float(resampled.attrs.get("distance_scale", 1.0)), 5),
        "n_points": int(len(resampled)),
        "channels": channels_from_resampled(resampled),
    }


def build_session_doc(
    session_id: str,
    year: int,
    race: str,
    session_type: str,
    track_length: float,
    grid: np.ndarray,
    drivers: list[dict],
) -> dict:
    return {
        "_id": session_id,
        "year": int(year),
        "race": race,
        "session_type": session_type,
        "track_length_m": round(float(track_length), 2),
        "n_points": int(len(grid)),
        "distance_m": rounded_list(grid, 1),  # shared by every lap of this session
        "drivers": drivers,
        "ingested_at": datetime.now(timezone.utc),
    }