import argparse
import sys
from pathlib import Path

# Let this script import the app package (run from the backend folder)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib.pyplot as plt
import numpy as np

from app.data_source import get_fastest_lap_telemetry, get_reference_lap_length, load_session
from app.resample import make_grid, resample_lap

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"


def main(year: int, race: str, session_type: str, d1: str, d2: str) -> None:
    session = load_session(year, race, session_type)

    track_length = get_reference_lap_length(session)
    grid = make_grid(track_length)
    print(f"Reference track length: {track_length:.1f} m | grid points: {len(grid)}")

    raw1 = get_fastest_lap_telemetry(session, d1)
    raw2 = get_fastest_lap_telemetry(session, d2)
    res1 = resample_lap(raw1, track_length, grid)
    res2 = resample_lap(raw2, track_length, grid)

    print(f"\nBefore: {d1} has {len(raw1)} samples, {d2} has {len(raw2)} samples")
    print(f"After:  {d1} has {len(res1)} points,  {d2} has {len(res2)} points")
    print(f"Same grid? {np.allclose(res1['Distance'], res2['Distance'])}")
    print(f"Distance scale applied: {d1} x{res1.attrs['distance_scale']:.4f}, "
          f"{d2} x{res2.attrs['distance_scale']:.4f}")

    # The first thing we could not do before: subtract one driver from the other
    speed_diff = res2["Speed"] - res1["Speed"]
    print(f"\nLargest speed advantage {d1}: {-speed_diff.min():.1f} km/h "
          f"at {res1['Distance'][speed_diff.idxmin()]:.0f} m")
    print(f"Largest speed advantage {d2}: {speed_diff.max():.1f} km/h "
          f"at {res1['Distance'][speed_diff.idxmax()]:.0f} m")

    fig, axes = plt.subplots(3, 1, figsize=(12, 11))

    # Panel 1: raw samples vs resampled points (zoom on 100 m)
    ax = axes[0]
    lo, hi = 500, 600
    for raw, res, code, color in ((raw1, res1, d1, "tab:blue"), (raw2, res2, d2, "tab:orange")):
        window = raw[(raw["Distance"] >= lo) & (raw["Distance"] <= hi)]
        ax.plot(window["Distance"], window["Speed"], "o", alpha=0.4, color=color,
                label=f"{code} raw samples")
        grid_window = res[(res["Distance"] >= lo) & (res["Distance"] <= hi)]
        ax.plot(grid_window["Distance"], grid_window["Speed"], "s-", color=color,
                label=f"{code} on grid")
    ax.set(title=f"Zoom {lo}-{hi} m: raw samples (faded) vs shared grid (solid)",
           xlabel="Distance (m)", ylabel="Speed (km/h)")
    ax.legend(ncol=2)

    # Panel 2: full-lap speed on the shared grid
    ax = axes[1]
    ax.plot(res1["Distance"], res1["Speed"], label=d1, color="tab:blue")
    ax.plot(res2["Distance"], res2["Speed"], label=d2, color="tab:orange")
    ax.set(title="Speed on the shared grid", xlabel="Distance (m)", ylabel="Speed (km/h)")
    ax.legend()

    # Panel 3: point-by-point speed difference
    ax = axes[2]
    ax.plot(res1["Distance"], speed_diff, color="black")
    ax.axhline(0, color="grey", linewidth=0.8)
    ax.fill_between(res1["Distance"], speed_diff, 0, where=speed_diff > 0,
                    color="tab:orange", alpha=0.3, label=f"{d2} faster")
    ax.fill_between(res1["Distance"], speed_diff, 0, where=speed_diff < 0,
                    color="tab:blue", alpha=0.3, label=f"{d1} faster")
    ax.set(title=f"Speed difference ({d2} minus {d1})", xlabel="Distance (m)",
           ylabel="km/h")
    ax.legend()

    for ax in axes:
        ax.grid(alpha=0.25)
    fig.suptitle(f"{year} {race} - {session_type}: {d1} vs {d2}", fontsize=14)
    fig.tight_layout()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / f"resample_{year}_{d1}_{d2}.png"
    fig.savefig(path, dpi=150)
    print(f"\nSaved plot to {path}")
    plt.show()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", type=int, default=2024)
    parser.add_argument("--race", default="Italian Grand Prix")
    parser.add_argument("--session", default="Qualifying")
    parser.add_argument("--d1", default="LEC")
    parser.add_argument("--d2", default="HAM")
    args = parser.parse_args()
    main(args.year, args.race, args.session, args.d1, args.d2)