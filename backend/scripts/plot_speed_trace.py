import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import tif1

REQUIRED_COLUMNS = ["Time", "Speed", "Distance"]
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"


def get_fastest_lap_telemetry(session, code: str) -> pd.DataFrame:
    """Telemetry of a driver's fastest lap, with a clean time-in-seconds column."""
    tel = session.get_driver(code).get_fastest_lap_tel().copy()

    missing = [c for c in REQUIRED_COLUMNS if c not in tel.columns]
    if missing:
        raise SystemExit(
            f"{code}: missing columns {missing}. Available: {tel.columns.tolist()}"
        )

    # Time may be a timedelta or a number depending on the source; normalise it
    if pd.api.types.is_timedelta64_dtype(tel["Time"]):
        seconds = tel["Time"].dt.total_seconds()
    else:
        seconds = tel["Time"].astype(float)
    tel["TimeSeconds"] = seconds - seconds.iloc[0]  # start every lap at 0 s
    return tel
# iloc stands for integer location, and is used to access a specific row or column in a DataFrame by its integer index. In this case, iloc[-1] is used to access the last row of the DataFrame, which contains the final value of the "TimeSeconds" and "Distance" columns for the fastest lap telemetry data.

def print_sync_report(tel1: pd.DataFrame, tel2: pd.DataFrame, d1: str, d2: str) -> None:
    print("\n--- Synchronization report ---")
    print(f"{d1}: {len(tel1)} samples | lap duration {tel1['TimeSeconds'].iloc[-1]:.3f} s"
          f" | distance covered {tel1['Distance'].iloc[-1]:.1f} m")
    print(f"{d2}: {len(tel2)} samples | lap duration {tel2['TimeSeconds'].iloc[-1]:.3f} s"
          f" | distance covered {tel2['Distance'].iloc[-1]:.1f} m")

    print(f"\nFirst 5 distance values {d1}:", np.round(tel1["Distance"].head(5).to_numpy(), 1))
    print(f"First 5 distance values {d2}:", np.round(tel2["Distance"].head(5).to_numpy(), 1))

    same_length = len(tel1) == len(tel2)
    same_grid = same_length and np.allclose(tel1["Distance"], tel2["Distance"])
    print(f"\nSame number of samples? {same_length}")
    print(f"Same distance grid?     {same_grid}")


def plot_comparison(tel1, tel2, d1, d2, title, save_path: Path) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(12, 11))

    # Panel 1: speed vs time (laps have different durations)
    ax = axes[0]
    ax.plot(tel1["TimeSeconds"], tel1["Speed"], label=d1, color="tab:blue")
    ax.plot(tel2["TimeSeconds"], tel2["Speed"], label=d2, color="tab:orange")
    ax.set(title="Speed vs time", xlabel="Time into lap (s)", ylabel="Speed (km/h)")
    ax.legend()

    # Panel 2: speed vs distance (this is the axis we actually want to compare on)
    ax = axes[1]
    ax.plot(tel1["Distance"], tel1["Speed"], label=d1, color="tab:blue")
    ax.plot(tel2["Distance"], tel2["Speed"], label=d2, color="tab:orange")
    ax.set(title="Speed vs distance", xlabel="Distance (m)", ylabel="Speed (km/h)")
    ax.legend()

    # Panel 3: zoom on 100 m so you can SEE the individual samples
    ax = axes[2]
    start = 500
    end = start + 100
    for tel, code, color in ((tel1, d1, "tab:blue"), (tel2, d2, "tab:orange")):
        window = tel[(tel["Distance"] >= start) & (tel["Distance"] <= end)]
        ax.plot(window["Distance"], window["Speed"], "o-", label=f"{code} samples", color=color)
    ax.set(title=f"Zoom: samples between {start} m and {end} m (they do not line up)",
           xlabel="Distance (m)", ylabel="Speed (km/h)")
    ax.legend()

    fig.suptitle(title, fontsize=14)
    fig.tight_layout()
    save_path.parent.mkdir(exist_ok=True)
    fig.savefig(save_path, dpi=150)
    print(f"\nSaved plot to {save_path}")
    plt.show()


def main(year: int, race: str, session_type: str, d1: str, d2: str) -> None:
    session = tif1.get_session(year, race, session_type)

    tel1 = get_fastest_lap_telemetry(session, d1)
    tel2 = get_fastest_lap_telemetry(session, d2)

    print_sync_report(tel1, tel2, d1, d2)

    title = f"{year} {race} - {session_type}: {d1} vs {d2} (fastest laps)"
    plot_comparison(tel1, tel2, d1, d2, title, OUTPUT_DIR / f"speed_{year}_{d1}_{d2}.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", type=int, default=2024)
    parser.add_argument("--race", default="Italian Grand Prix")
    parser.add_argument("--session", default="Qualifying")
    parser.add_argument("--d1", default="LEC")
    parser.add_argument("--d2", default="HAM")
    args = parser.parse_args()
    main(args.year, args.race, args.session, args.d1, args.d2)