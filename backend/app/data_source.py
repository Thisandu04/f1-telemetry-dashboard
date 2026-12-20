"""Single entry point for raw F1 data. Nothing else in the project imports tif1."""
from __future__ import annotations
from .serialize import to_native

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

def _as_pandas(df):
    """Accept a pandas DataFrame, or anything with .to_pandas() (e.g. polars)."""
    if isinstance(df, pd.DataFrame):
        return df
    if hasattr(df, "to_pandas"):
        return df.to_pandas()
    raise TypeError(f"Unsupported table type: {type(df)}")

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

_LAP_REQUIRED = ["Driver", "LapNumber", "LapTime"]
_LAP_OPTIONAL = ["Compound", "TyreLife", "Stint"]


def standardize_laps(raw: pd.DataFrame) -> pd.DataFrame:
    """Lap table with canonical columns: Driver, LapNumber, LapSeconds, S1, S2, S3 (+ optional)."""
    raw = _as_pandas(raw).reset_index(drop=True)
    missing = [c for c in _LAP_REQUIRED if c not in raw.columns]
    if missing:
        raise ValueError(f"Lap table missing {missing}. Available: {raw.columns.tolist()}")

    out = pd.DataFrame()
    out["Driver"] = raw["Driver"].astype(str)
    out["LapNumber"] = pd.to_numeric(raw["LapNumber"], errors="coerce")
    out["LapSeconds"] = _to_seconds(raw["LapTime"])
    for i in (1, 2, 3):
        col = f"Sector{i}Time"
        out[f"S{i}"] = _to_seconds(raw[col]) if col in raw.columns else np.nan
    for col in _LAP_OPTIONAL:
        if col in raw.columns:
            out[col] = raw[col].to_numpy()
    return out.dropna(subset=["LapNumber"]).reset_index(drop=True)


def get_laps(session) -> pd.DataFrame:
    """Every lap of every driver in the session, in canonical form."""
    return standardize_laps(session.laps)


_DRIVER_ALIASES = {
    "code": ["Abbreviation", "Driver", "driver", "Code", "name_acronym"],
    "number": ["DriverNumber", "Number", "number", "driver_number"],
    "full_name": ["FullName", "Name", "full_name", "BroadcastName"],
    "team": ["TeamName", "Team", "team", "team_name"],
    "team_color": ["TeamColor", "TeamColour", "team_color"],
}


def get_driver_info(session, codes: list[str]) -> list[dict]:
    """One dict per driver code. Extra details (name, team, colour) are added when the
    drivers table has matching columns; otherwise only the code is stored."""
    info = {code: {"code": code} for code in codes}
    raw = _as_pandas(session.drivers_df).reset_index(drop=True)
    columns = {
        key: next((c for c in options if c in raw.columns), None)
        for key, options in _DRIVER_ALIASES.items()
    }
    if columns["code"] is None:
        return list(info.values())

    for _, row in raw.iterrows():
        code = str(row[columns["code"]])
        if code not in info:
            continue
        for key, column in columns.items():
            if key == "code" or column is None:
                continue
            value = to_native(row[column])
            if key == "team_color" and isinstance(value, str) and len(value) == 6:
                value = "#" + value  # normalise "3671C6" -> "#3671C6"
            info[code][key] = value
    return list(info.values())