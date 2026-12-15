import numpy as np
import pandas as pd

from app.resample import make_grid, resample_lap

TRACK_LENGTH = 5000.0


def make_fake_lap(n_samples: int, lap_length: float, seed: int) -> pd.DataFrame:
    """A fake lap with irregular sample positions, like real telemetry."""
    rng = np.random.default_rng(seed)
    distance = np.sort(rng.uniform(0, lap_length, n_samples))
    distance[0], distance[-1] = 0.0, lap_length
    speed = 200 + 80 * np.sin(distance / 400)
    return pd.DataFrame({
        "TimeSeconds": distance / 70,
        "Distance": distance,
        "Speed": speed,
        "Throttle": np.clip(speed - 150, 0, 100),
        "Brake": (np.cos(distance / 400) < -0.9).astype(float),
        "Gear": np.clip((speed // 40).astype(int), 1, 8),
    })


def test_grid_starts_at_zero_and_ends_at_track_length():
    grid = make_grid(TRACK_LENGTH)
    assert grid[0] == 0.0
    assert grid[-1] == TRACK_LENGTH
    assert np.allclose(np.diff(grid), 5.0, atol=0.01)


def test_two_laps_end_on_identical_grids():
    lap_a = make_fake_lap(620, 4990.0, seed=1)
    lap_b = make_fake_lap(587, 5012.0, seed=2)
    res_a = resample_lap(lap_a, TRACK_LENGTH)
    res_b = resample_lap(lap_b, TRACK_LENGTH)
    assert len(res_a) == len(res_b)
    assert np.allclose(res_a["Distance"], res_b["Distance"])


def test_speed_is_recovered_accurately():
    lap = make_fake_lap(800, 5000.0, seed=3)
    res = resample_lap(lap, TRACK_LENGTH)
    expected = 200 + 80 * np.sin(res["Distance"] / 400)
    assert np.abs(res["Speed"] - expected).max() < 2.0


def test_gear_stays_integer_and_brake_stays_binary():
    lap = make_fake_lap(800, 5000.0, seed=4)
    res = resample_lap(lap, TRACK_LENGTH)
    assert res["Gear"].dtype.kind == "i"
    assert set(res["Gear"].unique()) <= set(lap["Gear"].unique())
    assert set(res["Brake"].unique()) <= {0, 1}


def test_scale_factor_is_recorded():
    lap = make_fake_lap(500, 4950.0, seed=5)
    res = resample_lap(lap, TRACK_LENGTH)
    assert abs(res.attrs["distance_scale"] - TRACK_LENGTH / 4950.0) < 1e-6