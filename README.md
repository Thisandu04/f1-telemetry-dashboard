# F1 Telemetry Analysis & Driver Performance Dashboard

Compare any two F1 drivers using real telemetry data (speed, throttle, brake,
gears, lap/sector times, cornering) with an ML-based corner performance analysis.

## Tech stack
Python, tif1, FastAPI, MongoDB, React, Plotly, scikit-learn

## Status
- Week 1 complete: data loading, speed trace, driver inputs and lap/sector
comparison for any two drivers. 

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
