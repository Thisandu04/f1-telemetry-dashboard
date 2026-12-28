# F1 Telemetry Analysis & Driver Performance Dashboard

Compare any two F1 drivers using real telemetry data (speed, throttle, brake,
gears, lap/sector times, cornering) with an ML-based corner performance analysis.

## Tech stack
Python, tif1, FastAPI, MongoDB, React, Plotly, scikit-learn

## Status
- Week 1 complete: data loading, speed trace, driver inputs and lap/sector
comparison for any two drivers. 

- Week 2 complete: telemetry is resampled onto a shared distance grid and stored
in MongoDB (sessions, laps, telemetry). Any two ingested drivers can be compared
from the database. Next: FastAPI backend.

## Setup

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows (use source .venv/bin/activate on Mac/Linux)
pip install -r requirements.txt
```

### Database
Create a MongoDB database (Atlas free tier or local Docker), then copy
`backend/.env.example` to `backend/.env` and set `MONGODB_URI`.
Verify the connection:
```bash
python scripts/check_db.py
```

## Usage
```bash
# ingest a session (every driver)
python scripts/ingest_session.py --year 2024 --race "Italian Grand Prix" --session Qualifying

# compare two drivers from the database
python scripts/compare_from_db.py --d1 LEC --d2 HAM
```

## Run the API
```bash
cd backend
python -m uvicorn app.main:app --reload
```
Interactive docs: http://127.0.0.1:8000/docs