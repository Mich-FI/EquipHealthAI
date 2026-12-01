from typing import Any


def evaluate_health(
    engine_temp: float | None,
    vibration: float | None,
    overdue_maintenance: int,
) -> tuple[str, list[str]]:
    reasons: list[str] = []
    status = "healthy"

    if engine_temp is not None and engine_temp >= 110:
        status = "critical"
        reasons.append(f"Engine temperature is critically high ({engine_temp:.1f} °C).")
    elif vibration is not None and vibration >= 9:
        status = "critical"
        reasons.append(f"Vibration is critically high ({vibration:.2f} mm/s).")
    elif (engine_temp is not None and engine_temp >= 100) or (
        vibration is not None and vibration >= 7
    ):
        status = "inspection"

    if status != "critical":
        if engine_temp is not None and engine_temp >= 100:
            reasons.append(f"Engine temperature exceeded 100 °C ({engine_temp:.1f} °C).")
        if vibration is not None and vibration >= 7:
            reasons.append(f"Vibration exceeded 7 mm/s ({vibration:.2f} mm/s).")

    if overdue_maintenance:
        if status == "healthy":
            status = "inspection"
        reasons.append(f"{overdue_maintenance} maintenance item(s) are overdue.")

    if status == "healthy" and (
        (engine_temp is not None and engine_temp >= 92)
        or (vibration is not None and vibration >= 5.8)
    ):
        status = "monitor"
        if engine_temp is not None and engine_temp >= 92:
            reasons.append(f"Engine temperature is elevated ({engine_temp:.1f} °C).")
        if vibration is not None and vibration >= 5.8:
            reasons.append(f"Vibration is elevated ({vibration:.2f} mm/s).")

    if not reasons:
        reasons.append("Readings are within configured limits.")
    return status, reasons


def serialize_vehicle(row: Any) -> dict[str, Any]:
    vehicle = dict(row)
    status, reasons = evaluate_health(
        vehicle.get("engine_temp"),
        vehicle.get("vibration"),
        vehicle["overdue_maintenance"],
    )
    vehicle["health_status"] = status
    vehicle["health_reasons"] = reasons
    return vehicle
