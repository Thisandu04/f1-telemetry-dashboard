"""Single entry point for raw F1 data. Nothing else in the project imports tif1."""
from __future__ import annotations

import numpy as np
import pandas as pd
import tif1

# Canonical column name -> names the data source may use for it
_ALIASES = {
    "Distance": ["Distance"],
    "Speed": ["Speed"],
    "Throttle": ["Throttle"],
    "Brake": ["Brake"],
    "Gear": ["nGear", "Gear", "gear"],
    "RPM": ["RPM"],
    "DRS": ["DRS"],
    "X": ["X"],
    "Y": ["Y"],
}
_REQUIRED = ["Distance", "Speed", "Throttle", "Brake", "Gear"]


def load_session(year: int, race: str, session_type: str):
    """Lazy handle: tif1 downloads data only when you ask for it."""
    return tif1.get_session(year, race, session_type)


def list_drivers(session) -> pd.DataFrame:
    """Drivers of this session, read from the data (never hardcoded)."""
    return session.drivers_df


def _to_seconds(series: pd.Series) -> pd.Series:
    if pd.api.types.is_timedelta64_dtype(series):
        return series.dt.total_seconds()
    return pd.to_numeric(series, errors="coerce")


def standardize_telemetry(raw: pd.DataFrame, label: str = "lap") -> pd.DataFrame:
    """Rename columns to our canonical names and clean types."""
    if "Time" not in raw.columns:
        raise ValueError(f"{label}: no 'Time' column. Available: {raw.columns.tolist()}")

    out = pd.DataFrame()
    out["TimeSeconds"] = _to_seconds(raw["Time"])

    for canonical, options in _ALIASES.items():
        source = next((name for name in options if name in raw.columns), None)
        if source is None:
            if canonical in _REQUIRED:
                raise ValueError(
                    f"{label}: missing '{canonical}'. Available: {raw.columns.tolist()}"
                )
            continue  # optional channel not present: skip it
        out[canonical] = raw[source].to_numpy()

    out = out.dropna(subset=["TimeSeconds"] + _REQUIRED).reset_index(drop=True)
    out["TimeSeconds"] = out["TimeSeconds"] - out["TimeSeconds"].iloc[0]
    out["Brake"] = out["Brake"].astype(float)  # bool -> 0.0 / 1.0
    out["Gear"] = out["Gear"].astype(int)
    return out


def get_fastest_lap_telemetry(session, code: str) -> pd.DataFrame:
    """Canonical telemetry of one driver's fastest lap."""
    raw = session.get_driver(code).get_fastest_lap_tel()
    return standardize_telemetry(raw, label=code)


def get_reference_lap_length(session) -> float:
    """Track length in metres, measured on the session's overall fastest lap."""
    raw = session.get_fastest_lap_tel()
    tel = standardize_telemetry(raw, label="overall fastest lap")
    return float(tel["Distance"].iloc[-1] - tel["Distance"].iloc[0])