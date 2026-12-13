"""Put any lap on a fixed distance grid so laps can be compared point by point."""
from __future__ import annotations

import numpy as np
import pandas as pd

GRID_STEP_M = 5.0

# How each channel is carried onto the grid
LINEAR_CHANNELS = ["TimeSeconds", "Speed", "Throttle", "RPM", "X", "Y"]  # smooth: interpolate
STEP_CHANNELS = ["Gear", "DRS"]                                          # discrete: last known value
BINARY_CHANNELS = ["Brake"]                                              # interpolate, then 0/1


def make_grid(track_length: float, step_m: float = GRID_STEP_M) -> np.ndarray:
    """Evenly spaced distances from 0 to track_length (inclusive)."""
    points = int(round(track_length / step_m)) + 1
    return np.linspace(0.0, track_length, points)


def _clean_distance(tel: pd.DataFrame) -> pd.DataFrame:
    """Distance must start at 0 and strictly increase for interpolation to be valid."""
    tel = tel.copy()
    tel["Distance"] = tel["Distance"] - tel["Distance"].iloc[0]
    tel["Distance"] = np.maximum.accumulate(tel["Distance"].to_numpy())
    return tel.drop_duplicates(subset="Distance", keep="first").reset_index(drop=True)


def resample_lap(tel: pd.DataFrame, track_length: float, grid: np.ndarray | None = None) -> pd.DataFrame:
    """Resample one lap onto the grid. Returns one row per grid point.

    The lap's distance is rescaled so it ends exactly at track_length.
    The scale factor is kept in result.attrs["distance_scale"].
    """
    if grid is None:
        grid = make_grid(track_length)

    tel = _clean_distance(tel)
    if len(tel) < 10:
        raise ValueError("Lap has too few telemetry samples to resample.")

    lap_length = float(tel["Distance"].iloc[-1])
    scale = track_length / lap_length
    if not 0.9 < scale < 1.1:
        raise ValueError(
            f"Lap length {lap_length:.0f} m is too far from track length {track_length:.0f} m."
        )
    distance = tel["Distance"].to_numpy() * scale

    out = pd.DataFrame({"Distance": grid})

    for col in LINEAR_CHANNELS:
        if col in tel.columns:
            values = tel[col].astype(float).interpolate().bfill().ffill().to_numpy()
            out[col] = np.interp(grid, distance, values)

    for col in STEP_CHANNELS:
        if col in tel.columns:
            values = tel[col].ffill().bfill().to_numpy()
            idx = np.searchsorted(distance, grid, side="right") - 1
            out[col] = values[np.clip(idx, 0, len(values) - 1)].astype(int)

    for col in BINARY_CHANNELS:
        if col in tel.columns:
            values = tel[col].astype(float).to_numpy()
            out[col] = (np.interp(grid, distance, values) >= 0.5).astype(int)

    out.attrs["distance_scale"] = scale
    return out 