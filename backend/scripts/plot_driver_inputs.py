import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import tif1

# Reuse the loader from Step 2 (works because Python puts this script's folder on sys.path)
from plot_speed_trace import get_fastest_lap_telemetry

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"
GEAR_CANDIDATES = ["nGear", "Gear", "gear"]
INPUT_COLUMNS = ["Speed", "Throttle", "Brake"]


def find_gear_column(tel: pd.DataFrame, code: str) -> str:
    for name in GEAR_CANDIDATES:
        if name in tel.columns:
            return name
    raise SystemExit(f"{code}: no gear column found. Available: {tel.columns.tolist()}")


def prepare(session, code: str) -> pd.DataFrame:
    tel = get_fastest_lap_telemetry(session, code)

    missing = [c for c in INPUT_COLUMNS if c not in tel.columns]
    if missing:
        raise SystemExit(f"{code}: missing columns {missing}. Available: {tel.columns.tolist()}")

    gear_col = find_gear_column(tel, code)
    tel["Gear"] = tel[gear_col].astype(int)

    # Brake: inspect first, then force to 0/1
    tel["BrakeOn"] = tel["Brake"].astype(float)

    # Derived braking intensity: deceleration in m/s^2 from speed and time
    speed_ms = tel["Speed"].to_numpy(dtype=float) / 3.6
    dt = np.diff(tel["TimeSeconds"].to_numpy(dtype=float))
    dt[dt <= 0] = np.nan  # guard against duplicate timestamps
    decel = -np.diff(speed_ms) / dt
    decel = np.append(decel, np.nan)
    tel["Decel"] = (
        pd.Series(decel, index=tel.index).rolling(5, center=True, min_periods=1).mean()
    )
    return tel


def inspect_brake_column(tel: pd.DataFrame, code: str) -> None:
    raw = tel["Brake"]
    unique = raw.unique()[:10]
    print(f"\n[{code}] Brake column dtype: {raw.dtype}")
    print(f"[{code}] Brake unique values: {unique}")
    print(f"[{code}] Samples with brake on: {tel['BrakeOn'].mean() * 100:.1f}%")


def print_summary(tel1, tel2, d1, d2) -> None:
    rows = []
    for tel, code in ((tel1, d1), (tel2, d2)):
        rows.append({
            "Driver": code,
            "Samples": len(tel),
            "Full throttle %": round((tel["Throttle"] >= 99).mean() * 100, 1),
            "Brake on %": round(tel["BrakeOn"].mean() * 100, 1),
            "Top gear": int(tel["Gear"].max()),
            "Gear changes": int((tel["Gear"].diff().fillna(0) != 0).sum()),
            "Max decel (m/s^2)": round(float(tel["Decel"].max()), 1),
        })
    print("\n--- Driver inputs summary ---")
    print(pd.DataFrame(rows).to_string(index=False))


def plot_inputs(tel1, tel2, d1, d2, title, save_path: Path) -> None:
    fig, axes = plt.subplots(5, 1, figsize=(12, 15), sharex=True)
    series = ((tel1, d1, "tab:blue"), (tel2, d2, "tab:orange"))

    for tel, code, color in series:
        axes[0].plot(tel["Distance"], tel["Speed"], label=code, color=color)
        axes[1].plot(tel["Distance"], tel["Throttle"], label=code, color=color)
        axes[2].step(tel["Distance"], tel["BrakeOn"], where="post", label=code, color=color)
        axes[3].step(tel["Distance"], tel["Gear"], where="post", label=code, color=color)
        axes[4].plot(tel["Distance"], tel["Decel"], label=code, color=color)

    axes[0].set(ylabel="Speed (km/h)", title="Speed")
    axes[1].set(ylabel="Throttle (%)", title="Throttle")
    axes[2].set(ylabel="Brake (0/1)", title="Brake (on/off only)")
    axes[3].set(ylabel="Gear", title="Gear")
    axes[4].set(ylabel="Deceleration (m/s²)", title="Derived braking intensity",
                xlabel="Distance (m)")
    axes[2].set_yticks([0, 1])
    axes[3].set_yticks(range(1, 9))
    for ax in axes:
        ax.legend(loc="upper right")
        ax.grid(alpha=0.25)

    fig.suptitle(title, fontsize=14)
    fig.tight_layout()
    save_path.parent.mkdir(exist_ok=True)
    fig.savefig(save_path, dpi=150)
    print(f"\nSaved plot to {save_path}")
    plt.show()


def main(year: int, race: str, session_type: str, d1: str, d2: str) -> None:
    session = tif1.get_session(year, race, session_type)
    tel1 = prepare(session, d1)
    tel2 = prepare(session, d2)

    inspect_brake_column(tel1, d1)
    inspect_brake_column(tel2, d2)
    print_summary(tel1, tel2, d1, d2)

    title = f"{year} {race} - {session_type}: {d1} vs {d2} driver inputs"
    plot_inputs(tel1, tel2, d1, d2, title, OUTPUT_DIR / f"inputs_{year}_{d1}_{d2}.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", type=int, default=2024)
    parser.add_argument("--race", default="Italian Grand Prix")
    parser.add_argument("--session", default="Qualifying")
    parser.add_argument("--d1", default="LEC")
    parser.add_argument("--d2", default="HAM")
    args = parser.parse_args()
    main(args.year, args.race, args.session, args.d1, args.d2)