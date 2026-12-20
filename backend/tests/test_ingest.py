import numpy as np
import pandas as pd
import pytest

from app.builders import (
    build_lap_docs,
    build_telemetry_doc,
    compute_track_length,
    pick_fastest_laps,
)
from app.data_source import standardize_laps
from app.resample import resample_lap
from tests.test_resample import make_fake_lap

SESSION_ID = "2024-test-race-qualifying"


def make_raw_laps() -> pd.DataFrame:
    def td(values):
        return pd.to_timedelta(values, unit="s")

    return pd.DataFrame({
        "Driver": ["LEC", "LEC", "HAM", "HAM"],
        "LapNumber": [1.0, 2.0, 1.0, 2.0],
        "LapTime": td([np.nan, 81.2, 82.0, 80.9]),
        "Sector1Time": td([np.nan, 27.0, 27.5, 26.9]),
        "Sector2Time": td([np.nan, 30.0, 30.2, 30.0]),
        "Sector3Time": td([np.nan, 24.2, 24.3, 24.0]),
        "Compound": ["SOFT", "SOFT", None, "SOFT"],
    })


def test_standardize_laps_converts_times_and_keeps_optional_columns():
    laps = standardize_laps(make_raw_laps())
    assert {"Driver", "LapNumber", "LapSeconds", "S1", "S2", "S3", "Compound"} <= set(laps.columns)
    assert laps.loc[1, "LapSeconds"] == pytest.approx(81.2)
    assert np.isnan(laps.loc[0, "LapSeconds"])  # the untimed lap stays, as NaN
    assert "TyreLife" not in laps.columns  # absent optional column is simply skipped


def test_standardize_laps_rejects_missing_required_columns():
    with pytest.raises(ValueError):
        standardize_laps(make_raw_laps().drop(columns=["LapTime"]))


def test_pick_fastest_laps_ignores_untimed_laps():
    fastest = pick_fastest_laps(standardize_laps(make_raw_laps()))
    assert fastest["LEC"]["lap_number"] == 2
    assert fastest["HAM"]["lap_number"] == 2
    assert fastest["HAM"]["lap_time_s"] == pytest.approx(80.9)


def test_lap_docs_have_plain_python_types_and_correct_flags():
    laps = standardize_laps(make_raw_laps())
    fastest = pick_fastest_laps(laps)
    docs = build_lap_docs(laps, SESSION_ID, fastest, with_telemetry={"LEC"})
    by_id = {d["_id"]: d for d in docs}

    lec2 = by_id[f"{SESSION_ID}:LEC:2"]
    assert lec2["is_fastest"] is True and lec2["has_telemetry"] is True
    assert type(lec2["lap_time_s"]) is float and type(lec2["lap_number"]) is int

    lec1 = by_id[f"{SESSION_ID}:LEC:1"]
    assert lec1["lap_time_s"] is None and lec1["is_fastest"] is False

    ham2 = by_id[f"{SESSION_ID}:HAM:2"]
    assert ham2["is_fastest"] is True and ham2["has_telemetry"] is False  # no telemetry stored
    assert by_id[f"{SESSION_ID}:HAM:1"]["compound"] is None


def test_telemetry_doc_matches_the_grid_and_uses_plain_types():
    resampled = resample_lap(make_fake_lap(800, 5000.0, seed=3), 5000.0)
    doc = build_telemetry_doc(SESSION_ID, "LEC", 2, 81.2, 81.19, resampled)

    assert doc["_id"] == f"{SESSION_ID}:LEC:2"
    assert doc["n_points"] == len(resampled)
    assert set(doc["channels"]) == {"time_s", "speed", "throttle", "brake", "gear"}
    assert all(len(values) == doc["n_points"] for values in doc["channels"].values())
    assert type(doc["channels"]["gear"][0]) is int
    assert type(doc["channels"]["speed"][0]) is float


def test_track_length_is_the_median():
    assert compute_track_length([5000.0, 5004.0, 5100.0]) == 5004.0
    with pytest.raises(ValueError):
        compute_track_length([])