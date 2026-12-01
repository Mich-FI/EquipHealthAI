import os
import sqlite3
from contextlib import closing
from pathlib import Path


DATABASE_PATH = Path(os.getenv("DATABASE_PATH", "data/fleet.db"))


def get_connection() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


def initialize_database() -> None:
    with closing(get_connection()) as connection, connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS vehicles (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                vehicle_type TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS telemetry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_id TEXT NOT NULL REFERENCES vehicles(id),
                recorded_at TEXT NOT NULL,
                engine_temp REAL NOT NULL,
                vibration REAL NOT NULL,
                operating_hours REAL NOT NULL,
                fuel_consumption REAL NOT NULL,
                sensor_status TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS telemetry_vehicle_recorded_idx
                ON telemetry(vehicle_id, recorded_at DESC);

            CREATE TABLE IF NOT EXISTS maintenance_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_id TEXT NOT NULL REFERENCES vehicles(id),
                component TEXT NOT NULL,
                description TEXT NOT NULL,
                performed_at TEXT NOT NULL,
                due_at TEXT NOT NULL
            );
            """
        )
