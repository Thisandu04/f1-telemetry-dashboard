import numpy as np
import pandas as pd

from app.serialize import rounded_list, to_native


def test_numpy_scalars_become_python_types():
    assert type(to_native(np.int64(3))) is int
    assert type(to_native(np.float64(1.5))) is float
    assert type(to_native(np.bool_(True))) is bool


def test_nan_and_nat_become_none():
    assert to_native(float("nan")) is None
    assert to_native(np.nan) is None
    assert to_native(pd.NaT) is None


def test_timedelta_becomes_seconds():
    assert to_native(pd.Timedelta(seconds=81.5)) == 81.5


def test_nested_structures_are_converted():
    out = to_native({"a": np.array([1.0, np.nan]), "b": [np.int64(2)]})
    assert out == {"a": [1.0, None], "b": [2]}
    assert type(out["b"][0]) is int


def test_rounded_list():
    assert rounded_list([1.23456, 2.0], 2) == [1.23, 2.0]