import math
import random
import sqlite3
from datetime import datetime, timedelta, timezone


VEHICLE_COUNT = 20
HISTORY_HOURS = 24


def seed_fleet(connection: sqlite3.Connection) -> None:
    if connection.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]:
        return

    now = datetime.now(timezone.utc)
    vehicle_types = ("Tracked vehicle", "Support truck", "Utility vehicle", "Generator")
    for number in range(1, VEHICLE_COUNT + 1):
        vehicle_id = f"MACHINE-{number:02d}"
        connection.execute(
            "INSERT INTO vehicles (id, name, vehicle_type, created_at) VALUES (?, ?, ?, ?)",
            (
                vehicle_id,
                f"Machine {number:02d}",
                vehicle_types[(number - 1) % len(vehicle_types)],
                now.isoformat(),
            ),
        )

        due_days_ago = 30 if number == 7 else (number * 11) % 220 - 80
        due_at = now - timedelta(days=due_days_ago)
        connection.execute(
            """
            INSERT INTO maintenance_records
                (vehicle_id, component, description, performed_at, due_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                vehicle_id,
                "Bearing assembly" if number == 7 else "Routine service",
                "Simulated bearing inspection" if number == 7 else "Scheduled service",
                (due_at - timedelta(days=180)).isoformat(),
                due_at.isoformat(),
            ),
        )

        operating_hours = 1200.0 + number * 73
        for hour in range(HISTORY_HOURS):
            if number == 7:
                vibration = 3.1 + hour * 0.2 + random.uniform(-0.12, 0.12)
                engine_temp = 81 + hour * 0.35 + random.uniform(-1.5, 1.5)
            else:
                vibration = 2.4 + (number % 5) * 0.3 + random.uniform(-0.35, 0.35)
                engine_temp = 78 + (number % 6) * 2 + random.uniform(-3, 3)

            recorded_at = now - timedelta(hours=HISTORY_HOURS - hour - 1)
            connection.execute(
                """
                INSERT INTO telemetry (
                    vehicle_id, recorded_at, engine_temp, vibration, operating_hours,
                    fuel_consumption, sensor_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    vehicle_id,
                    recorded_at.isoformat(),
                    round(engine_temp, 2),
                    round(vibration, 2),
                    round(operating_hours + hour, 1),
                    round(16 + number % 8 + math.sin(hour / 3) * 1.5, 2),
                    "online",
                ),
            )
    connection.commit()


def generate_telemetry_step(connection: sqlite3.Connection) -> int:
    vehicles = connection.execute(
        """
        SELECT v.id, COALESCE(t.engine_temp, 80) AS engine_temp,
               COALESCE(t.vibration, 3) AS vibration,
               COALESCE(t.operating_hours, 0) AS operating_hours,
               COALESCE(t.fuel_consumption, 20) AS fuel_consumption
        FROM vehicles v
        LEFT JOIN telemetry t ON t.id = (
            SELECT latest.id FROM telemetry latest
            WHERE latest.vehicle_id = v.id
            ORDER BY latest.recorded_at DESC, latest.id DESC LIMIT 1
        )
        """
    ).fetchall()
    now = datetime.now(timezone.utc).isoformat()
    for row in vehicles:
        is_machine_07 = row["id"] == "MACHINE-07"
        connection.execute(
            """
            INSERT INTO telemetry (
                vehicle_id, recorded_at, engine_temp, vibration, operating_hours,
                fuel_consumption, sensor_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                row["id"],
                now,
                round(row["engine_temp"] + random.uniform(-1.2, 1.2), 2),
                round(
                    row["vibration"] + (0.18 if is_machine_07 else 0)
                    + random.uniform(-0.12, 0.12),
                    2,
                ),
                round(row["operating_hours"] + 1, 1),
                round(row["fuel_consumption"] + random.uniform(-0.8, 0.8), 2),
                "online",
            ),
        )
    connection.commit()
    return len(vehicles)
