import argparse

import tif1


def main(year: int, race: str, session_type: str, d1: str, d2: str) -> None:
    session = tif1.get_session(year, race, session_type)

    # Drivers come from the session, never hardcoded
    print("Drivers in this session:")
    print(session.drivers_df.to_string(index=False))

    # Fastest lap of every driver
    fastest = session.get_fastest_laps(by_driver=True)
    print("\nFastest laps:")
    print(fastest[["Driver", "LapTime", "LapTimeSeconds"]].to_string(index=False))

    # Telemetry of the two chosen drivers' fastest laps
    for code in (d1, d2):
        tel = session.get_driver(code).get_fastest_lap_tel()
        print(f"\n{code}: {len(tel)} telemetry samples")
        print("Columns:", tel.columns.tolist())
        print(tel.head())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", type=int, default=2024)
    parser.add_argument("--race", default="Italian Grand Prix")
    parser.add_argument("--session", default="Qualifying")
    parser.add_argument("--d1", default="LEC")
    parser.add_argument("--d2", default="HAM")
    args = parser.parse_args()
    main(args.year, args.race, args.session, args.d1, args.d2)