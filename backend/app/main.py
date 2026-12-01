from contextlib import asynccontextmanager
from contextlib import closing
from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query
import sqlite3

from app.database import get_connection, initialize_database
from app.health import serialize_vehicle
from app.simulation import generate_telemetry_step, seed_fleet


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    with closing(get_connection()) as connection:
        seed_fleet(connection)
    yield


app = FastAPI(
    title="Fleet Health API",
    description="Simulated vehicle telemetry and maintenance records.",
    version="0.1.0",
    lifespan=lifespan,
)


def database_connection():
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.close()


def load_vehicles(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = connection.execute(
        """
        SELECT v.id, v.name, v.vehicle_type,
               t.recorded_at AS last_seen, t.engine_temp, t.vibration,
               t.operating_hours, t.fuel_consumption, t.sensor_status,
               COALESCE(m.overdue_maintenance, 0) AS overdue_maintenance
        FROM vehicles v
        LEFT JOIN telemetry t ON t.id = (
            SELECT latest.id FROM telemetry latest
            WHERE latest.vehicle_id = v.id
            ORDER BY latest.recorded_at DESC, latest.id DESC LIMIT 1
        )
        LEFT JOIN (
            SELECT vehicle_id, COUNT(*) AS overdue_maintenance
            FROM maintenance_records
            WHERE due_at < ?
            GROUP BY vehicle_id
        ) m ON m.vehicle_id = v.id
        ORDER BY v.id
        """,
        (datetime.now(timezone.utc).isoformat(),),
    ).fetchall()
    return [serialize_vehicle(row) for row in rows]


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/vehicles")
def list_vehicles(
    connection: sqlite3.Connection = Depends(database_connection),
) -> list[dict[str, Any]]:
    return load_vehicles(connection)


@app.get("/vehicles/{vehicle_id}")
def get_vehicle(
    vehicle_id: str,
    connection: sqlite3.Connection = Depends(database_connection),
) -> dict[str, Any]:
    vehicle = next(
        (item for item in load_vehicles(connection) if item["id"] == vehicle_id),
        None,
    )
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    vehicle["maintenance_history"] = [
        dict(row)
        for row in connection.execute(
            """
            SELECT component, description, performed_at, due_at
            FROM maintenance_records WHERE vehicle_id = ?
            ORDER BY due_at DESC
            """,
            (vehicle_id,),
        ).fetchall()
    ]
    return vehicle


@app.get("/vehicles/{vehicle_id}/telemetry")
def get_vehicle_telemetry(
    vehicle_id: str,
    limit: int = Query(default=24, ge=1, le=500),
    connection: sqlite3.Connection = Depends(database_connection),
) -> list[dict[str, Any]]:
    exists = connection.execute(
        "SELECT 1 FROM vehicles WHERE id = ?", (vehicle_id,)
    ).fetchone()
    if exists is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return [
        dict(row)
        for row in connection.execute(
            """
            SELECT recorded_at, engine_temp, vibration, operating_hours,
                   fuel_consumption, sensor_status
            FROM telemetry WHERE vehicle_id = ?
            ORDER BY recorded_at DESC, id DESC LIMIT ?
            """,
            (vehicle_id, limit),
        ).fetchall()[::-1]
    ]


@app.get("/alerts")
def list_alerts(
    connection: sqlite3.Connection = Depends(database_connection),
) -> list[dict[str, Any]]:
    return [
        vehicle
        for vehicle in load_vehicles(connection)
        if vehicle["health_status"] != "healthy"
    ]


@app.post("/simulation/step")
def simulation_step(
    connection: sqlite3.Connection = Depends(database_connection),
) -> dict[str, int | str]:
    count = generate_telemetry_step(connection)
    return {"generated": count, "recorded_at": datetime.now(timezone.utc).isoformat()}
