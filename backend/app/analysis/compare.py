"""Pure comparison maths on two laps that share a distance grid."""
from __future__ import annotations

import numpy as np

from ..serialize import rounded_list


def compare_laps(distance: list[float], a: dict, b: dict) -> dict:
    """a and b are channel dicts. Differences are b minus a."""
    dist = np.asarray(distance, dtype=float)
    time_a, time_b = np.asarray(a["time_s"], float), np.asarray(b["time_s"], float)
    speed_a, speed_b = np.asarray(a["speed"], float), np.asarray(b["speed"], float)
    if not len(dist) == len(time_a) == len(time_b) == len(speed_a) == len(speed_b):
        raise ValueError("Laps are not on the same distance grid.")

    delta = time_b - time_a  # above 0: driver a is ahead
    best_a, best_b = int(np.nanargmax(delta)), int(np.nanargmin(delta))
    return {
        "time_delta_s": rounded_list(delta, 3),
        "speed_diff_kmh": rounded_list(speed_b - speed_a, 2),
        "telemetry_gap_s": round(float(delta[-1]), 3),
        "d1_max_lead_s": round(max(float(delta[best_a]), 0.0), 3),
        "d1_max_lead_at_m": round(float(dist[best_a]), 1),
        "d2_max_lead_s": round(max(float(-delta[best_b]), 0.0), 3),
        "d2_max_lead_at_m": round(float(dist[best_b]), 1),
    }


def sector_ends(distance: list[float], time_s: list[float], s1: float | None, s2: float | None) -> list[float]:
    """Approximate distance where sectors 1 and 2 end, from the lap's time trace."""
    if s1 is None or s2 is None:
        return []
    ends = np.interp([s1, s1 + s2], np.asarray(time_s, float), np.asarray(distance, float))
    return rounded_list(ends, 1)