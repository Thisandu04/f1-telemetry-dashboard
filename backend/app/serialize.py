"""Convert numpy/pandas values into plain Python types that MongoDB can store."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd


def to_native(value):
    """Recursively convert to plain Python. NaN, inf and NaT become None."""
    if value is None or value is pd.NaT:
        return None
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, (np.floating, float)):
        number = float(value)
        return None if math.isnan(number) or math.isinf(number) else number
    if isinstance(value, pd.Timedelta):
        return value.total_seconds()
    if isinstance(value, np.ndarray):
        return [to_native(v) for v in value.tolist()]
    if isinstance(value, (list, tuple)):
        return [to_native(v) for v in value]
    if isinstance(value, dict):
        return {str(k): to_native(v) for k, v in value.items()}
    return value


def rounded_list(values, decimals: int) -> list:
    """Round an array and return it as a list of plain floats (smaller documents)."""
    return to_native(np.round(np.asarray(values, dtype=float), decimals))