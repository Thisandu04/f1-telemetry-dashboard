import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import tif1
from matplotlib.patches import Patch

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"
SECTOR_COLUMNS = ["Sector1Time", "Sector2Time", "Sector3Time"]
REQUIRED_COLUMNS = ["Driver", "LapNumber", "LapTime"] + SECTOR_COLUMNS


def to_seconds(series: pd.Series) -> pd.Series:
    """Timedelta or numeric column -> float seconds."""
    if pd.api.types.is_timedelta64_dtype(series):
        return series.dt.total_seconds()
    return pd.to_numeric(series, errors="coerce")


def fmt_lap(seconds: float) -> str:
    if seconds is None or np.isnan(seconds):
        return "n/a"
    minutes, rest = divmod(seconds, 60)
    return f"{int(minutes)}:{rest:06.3f}"


def get_driver_laps(session, code: str) -> pd.DataFrame:
    """All timed laps of one driver, with LapSeconds and S1/S2/S3 in seconds."""
    laps = session.laps
    missing = [c for c in REQUIRED_COLUMNS if c not in laps.columns]
    if missing:
        raise SystemExit(f"Missing columns {missing}. Available: {laps.columns.tolist()}")

    df = laps[laps["Driver"] == code].copy().reset_index(drop=True)
    if df.empty:
        raise SystemExit(f"{code}: no laps found in this session. Check the driver code.")

    df["LapSeconds"] = to_seconds(df["LapTime"])
    for i, col in enumerate(SECTOR_COLUMNS, start=1):
        df[f"S{i}"] = to_seconds(df[col])

    df = df.dropna(subset=["LapSeconds"]).reset_index(drop=True)
    if df.empty:
        raise SystemExit(f"{code}: no timed laps in this session.")
    return df.sort_values("LapNumber").reset_index(drop=True)


def summarize_driver(df: pd.DataFrame) -> dict:
    fastest_row = df.loc[df["LapSeconds"].idxmin()]
    lap_sectors = [float(fastest_row[f"S{i}"]) for i in (1, 2, 3)]
    best_sectors = [float(df[f"S{i}"].min()) for i in (1, 2, 3)]  # NaN values are skipped
    return {
        "timed_laps": len(df),
        "fastest": float(fastest_row["LapSeconds"]),
        "fastest_lap_number": int(fastest_row["LapNumber"]),
        "lap_sectors": lap_sectors,
        "best_sectors": best_sectors,
        "theoretical_best": float(np.sum(best_sectors)),  # NaN if any sector is missing
    }


def print_report(s1: dict, s2: dict, d1: str, d2: str) -> None:
    rows = []
    for s, code in ((s1, d1), (s2, d2)):
        rows.append({
            "Driver": code,
            "Timed laps": s["timed_laps"],
            "Fastest lap": fmt_lap(s["fastest"]),
            "On lap #": s["fastest_lap_number"],
            "S1": f"{s['lap_sectors'][0]:.3f}",
            "S2": f"{s['lap_sectors'][1]:.3f}",
            "S3": f"{s['lap_sectors'][2]:.3f}",
            "Theoretical best": fmt_lap(s["theoretical_best"]),
        })
    print("\n--- Lap and sector summary (fastest lap sectors) ---")
    print(pd.DataFrame(rows).to_string(index=False))

    gap = s2["fastest"] - s1["fastest"]
    faster = d1 if gap > 0 else d2
    print(f"\n{faster} has the faster lap by {abs(gap):.3f} s")

    for i in range(3):
        diff = s2["lap_sectors"][i] - s1["lap_sectors"][i]
        who = d1 if diff > 0 else d2
        print(f"Sector {i + 1}: {who} faster by {abs(diff):.3f} s")

    # Sanity check: the three sectors should add up to the lap time
    for s, code in ((s1, d1), (s2, d2)):
        error = abs(sum(s["lap_sectors"]) - s["fastest"])
        print(f"Check {code}: |S1+S2+S3 - lap time| = {error:.3f} s")


def plot_laps(laps1, laps2, s1, s2, d1, d2, title, save_path: Path) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(12, 10))

    # Panel 1: lap time per lap number (slow laps hidden so the scale stays readable)
    ax = axes[0]
    cutoff = min(s1["fastest"], s2["fastest"]) * 1.10
    hidden = 0
    for df, code, color in ((laps1, d1, "tab:blue"), (laps2, d2, "tab:orange")):
        shown = df[df["LapSeconds"] <= cutoff]
        hidden += len(df) - len(shown)
        ax.plot(shown["LapNumber"], shown["LapSeconds"], "o-", label=code, color=color)
    ax.set(
        title=f"Lap times ({hidden} laps slower than 110% of the best are hidden)",
        xlabel="Lap number",
        ylabel="Lap time (s)",
    )
    ax.legend()
    ax.grid(alpha=0.25)

    # Panel 2: where does the gap come from? (driver 2 minus driver 1)
    ax = axes[1]
    labels = ["Sector 1", "Sector 2", "Sector 3", "Lap"]
    fast_delta = [s2["lap_sectors"][i] - s1["lap_sectors"][i] for i in range(3)]
    fast_delta.append(s2["fastest"] - s1["fastest"])
    best_delta = [s2["best_sectors"][i] - s1["best_sectors"][i] for i in range(3)]
    best_delta.append(s2["theoretical_best"] - s1["theoretical_best"])

    x = np.arange(len(labels))
    width = 0.38
    for offset, values, hatch in ((-width / 2, fast_delta, ""), (width / 2, best_delta, "//")):
        colors = ["tab:blue" if v > 0 else "tab:orange" for v in values]
        bars = ax.bar(x + offset, values, width, color=colors, hatch=hatch, edgecolor="white")
        text = [f"{v:+.3f}" if not np.isnan(v) else "n/a" for v in values]
        ax.bar_label(bars, labels=text, padding=2, fontsize=9)

    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set(
        title=f"Time difference ({d2} minus {d1}), in seconds",
        ylabel="Seconds",
    )
    ax.legend(
        handles=[
            Patch(facecolor="tab:blue", label=f"{d1} faster"),
            Patch(facecolor="tab:orange", label=f"{d2} faster"),
            Patch(facecolor="lightgrey", label="Fastest lap"),
            Patch(facecolor="lightgrey", hatch="//", edgecolor="white", label="Best sectors"),
        ]
    )
    ax.grid(alpha=0.25, axis="y")

    fig.suptitle(title, fontsize=14)
    fig.tight_layout()
    save_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(save_path, dpi=150)
    print(f"\nSaved plot to {save_path}")
    plt.show()


def main(year: int, race: str, session_type: str, d1: str, d2: str) -> None:
    session = tif1.get_session(year, race, session_type)

    laps1 = get_driver_laps(session, d1)
    laps2 = get_driver_laps(session, d2)
    s1 = summarize_driver(laps1)
    s2 = summarize_driver(laps2)

    print_report(s1, s2, d1, d2)
    title = f"{year} {race} - {session_type}: {d1} vs {d2}"
    plot_laps(laps1, laps2, s1, s2, d1, d2, title, OUTPUT_DIR / f"laps_{year}_{d1}_{d2}.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", type=int, default=2024)
    parser.add_argument("--race", default="Italian Grand Prix")
    parser.add_argument("--session", default="Qualifying")
    parser.add_argument("--d1", default="LEC")
    parser.add_argument("--d2", default="HAM")
    args = parser.parse_args()
    main(args.year, args.race, args.session, args.d1, args.d2)