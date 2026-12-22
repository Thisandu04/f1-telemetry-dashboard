import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bson
import matplotlib.pyplot as plt
import numpy as np

from app.db import close_client, get_db
from app.schema import SESSIONS, TELEMETRY, make_session_id

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"


def main(year: int, race: str, session_type: str, d1: str, d2: str) -> None:
    db = get_db()
    session_id = make_session_id(year, race, session_type)
    session = db[SESSIONS].find_one({"_id": session_id})
    if session is None:
        raise SystemExit(f"{session_id} is not in the database. Run ingest_session.py first.")

    available = [d["code"] for d in session["drivers"] if d.get("has_telemetry")]
    print(f"Drivers with telemetry: {available}")

    docs = {}
    for code in (d1, d2):
        doc = db[TELEMETRY].find_one({"session_id": session_id, "driver": code})
        if doc is None:
            raise SystemExit(f"No telemetry stored for {code}. Choose from: {available}")
        docs[code] = doc
        print(f"{code}: lap {doc['lap_number']}, {doc['lap_time_s']} s, "
              f"{doc['n_points']} points, document size {len(bson.encode(doc)) / 1024:.0f} KB")

    distance = np.array(session["distance_m"])
    a, b = docs[d1]["channels"], docs[d2]["channels"]
    speed_diff = np.array(b["speed"]) - np.array(a["speed"])
    time_delta = np.array(b["time_s"]) - np.array(a["time_s"])  # > 0: d1 is ahead

    gap = docs[d2]["lap_time_s"] - docs[d1]["lap_time_s"]
    print(f"\nOfficial lap time gap ({d2} minus {d1}): {gap:+.3f} s")
    print(f"Delta at the end of the lap from telemetry:  {time_delta[-1]:+.3f} s")
    print(f"Largest lead for {d1}: {time_delta.max():+.3f} s at {distance[time_delta.argmax()]:.0f} m")
    print(f"Largest lead for {d2}: {time_delta.min():+.3f} s at {distance[time_delta.argmin()]:.0f} m")

    fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    axes[0].plot(distance, a["speed"], label=d1, color="tab:blue")
    axes[0].plot(distance, b["speed"], label=d2, color="tab:orange")
    axes[0].set(ylabel="Speed (km/h)", title="Speed (read from MongoDB)")
    axes[0].legend()

    axes[1].plot(distance, speed_diff, color="black")
    axes[1].axhline(0, color="grey", linewidth=0.8)
    axes[1].set(ylabel="km/h", title=f"Speed difference ({d2} minus {d1})")

    axes[2].plot(distance, time_delta, color="tab:red")
    axes[2].axhline(0, color="grey", linewidth=0.8)
    axes[2].set(ylabel="seconds", xlabel="Distance (m)",
                title=f"Time delta ({d2} minus {d1}): above 0 means {d1} is ahead")

    for ax in axes:
        ax.grid(alpha=0.25)
    fig.suptitle(f"{session_id}: {d1} vs {d2}", fontsize=14)
    fig.tight_layout()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / f"db_compare_{session_id}_{d1}_{d2}.png"
    fig.savefig(path, dpi=150)
    print(f"\nSaved plot to {path}")
    close_client()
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