# Fleet Health Prototype

A small, local prototype for a simulated fleet using FastAPI, SQLite, and Streamlit. NASA data is not connected yet; the database currently contains synthetic telemetry and maintenance records so a NASA source can be evaluated and added later.

## Run locally

Requires Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=backend uvicorn app.main:app --reload
```

In another terminal:

```bash
streamlit run dashboard/app.py
```

The API is at <http://localhost:8000>, its interactive docs are at <http://localhost:8000/docs>, and the dashboard is at <http://localhost:8501>. The first API start creates `data/fleet.db`, seeds 20 simulated vehicles, 24 hours of readings per vehicle, and maintenance history.

## Run with Docker Compose

```bash
docker compose up --build
```

The dashboard and API are available on ports 8501 and 8000. SQLite data persists in `./data`.

## API

- `GET /health` — API health check
- `GET /vehicles` — fleet overview and rule-based health assessment
- `GET /vehicles/{vehicle_id}` — vehicle details and maintenance history
- `GET /vehicles/{vehicle_id}/telemetry?limit=24` — recent readings (limit 1–500)
- `GET /alerts` — vehicles requiring monitoring or inspection
- `POST /simulation/step` — generate and save one new reading for each vehicle

The initial health rules are intentionally transparent demo thresholds, not validated maintenance guidance. Machine 07 is seeded with increasing vibration and an overdue simulated bearing inspection to exercise the inspection workflow. The API provides the evidence and reasons; there is no LLM or NASA dataset integration yet.
