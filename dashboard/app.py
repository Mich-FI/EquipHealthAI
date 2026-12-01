import os

import pandas as pd
import requests
import streamlit as st


API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
STATUS_COLORS = {
    "healthy": "🟢",
    "monitor": "🟡",
    "inspection": "🟠",
    "critical": "🔴",
}

st.set_page_config(page_title="Fleet Health", page_icon="🚚", layout="wide")
st.title("Fleet Health Dashboard")
st.caption("Simulated fleet telemetry and maintenance status")


def api_get(path: str):
    response = requests.get(f"{API_URL}{path}", timeout=5)
    response.raise_for_status()
    return response.json()


def api_post(path: str):
    response = requests.post(f"{API_URL}{path}", timeout=10)
    response.raise_for_status()
    return response.json()


try:
    vehicles = api_get("/vehicles")
except requests.RequestException as exc:
    st.error(f"Could not connect to the API at {API_URL}: {exc}")
    st.stop()

counts = pd.Series([vehicle["health_status"] for vehicle in vehicles]).value_counts()
healthy = int(counts.get("healthy", 0))
attention = len(vehicles) - healthy
critical = int(counts.get("critical", 0))

metric_columns = st.columns(4)
metric_columns[0].metric("Fleet size", len(vehicles))
metric_columns[1].metric("Healthy", healthy)
metric_columns[2].metric("Needs attention", attention)
metric_columns[3].metric("Critical", critical)

controls = st.columns([1, 5])
with controls[0]:
    if st.button("Generate next readings", type="primary"):
        try:
            result = api_post("/simulation/step")
            st.success(f"Stored readings for {result['generated']} vehicles.")
            st.rerun()
        except requests.RequestException as exc:
            st.error(f"Could not generate readings: {exc}")

st.subheader("Fleet overview")
fleet_rows = [
    {
        "Status": f"{STATUS_COLORS.get(vehicle['health_status'], '⚪')} {vehicle['health_status']}",
        "Vehicle": vehicle["name"],
        "ID": vehicle["id"],
        "Type": vehicle["vehicle_type"],
        "Engine °C": vehicle["engine_temp"],
        "Vibration mm/s": vehicle["vibration"],
        "Operating hours": vehicle["operating_hours"],
        "Fuel L/h": vehicle["fuel_consumption"],
        "Sensor": vehicle["sensor_status"],
        "Reason": " ".join(vehicle["health_reasons"]),
    }
    for vehicle in vehicles
]
st.dataframe(pd.DataFrame(fleet_rows), width="stretch", hide_index=True)

vehicle_options = {f"{item['name']} ({item['id']})": item["id"] for item in vehicles}
selected_label = st.selectbox("Inspect a vehicle", list(vehicle_options))
selected_id = vehicle_options[selected_label]

try:
    details = api_get(f"/vehicles/{selected_id}")
    history = api_get(f"/vehicles/{selected_id}/telemetry?limit=48")
except requests.RequestException as exc:
    st.error(f"Could not load vehicle details: {exc}")
    st.stop()

st.subheader(f"{details['name']} details")
st.write("**Assessment:** " + " ".join(details["health_reasons"]))
if history:
    chart_data = pd.DataFrame(history).set_index("recorded_at")
    chart_columns = st.columns(2)
    chart_columns[0].caption("Engine temperature (°C)")
    chart_columns[0].line_chart(chart_data["engine_temp"])
    chart_columns[1].caption("Vibration (mm/s)")
    chart_columns[1].line_chart(chart_data["vibration"])

st.caption("Maintenance history")
st.dataframe(
    pd.DataFrame(details["maintenance_history"]),
    width="stretch",
    hide_index=True,
)
