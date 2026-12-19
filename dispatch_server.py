from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
import math

app = FastAPI(title="PulseZero Autonomous Emergency Dispatch API")

# Allow dashboard.html to fetch data locally
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory store for live hackathon demo
active_alerts = []

# Simulated 108 Ambulance Fleet near Pollachi - Coimbatore Highway
AMBULANCE_FLEET = [
    {"id": "TN-38-108-A1", "lat": 10.7850, "lon": 77.0120, "status": "AVAILABLE", "base": "Kinathukadavu GH"},
    {"id": "TN-38-108-B4", "lat": 10.6609, "lon": 77.0048, "status": "AVAILABLE", "base": "Pollachi GH"},
    {"id": "TN-38-108-C2", "lat": 10.9027, "lon": 76.9660, "status": "AVAILABLE", "base": "Coimbatore South"},
]

class CrashAlert(BaseModel):
    rider_name: str
    blood_group: str
    emergency_contact: str
    latitude: float
    longitude: float
    impact_g_force: float
    speed_before_crash_kmh: float
    acoustic_db: float
    relay_mode: str  # "DIRECT_4G" or "BLE_MESH_OFFLINE_RELAY"

def calculate_distance_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def predict_trauma_severity(g_force: float, speed: float):
    if g_force >= 12.0 or speed >= 60:
        return "CRITICAL (High Risk of Head/Internal Trauma - Prep ICU & Blood)"
    elif g_force >= 7.0:
        return "MODERATE-SEVERE (Fracture/Concussion Likely - Prep ER Bay)"
    return "MODERATE (Observation & Rapid Triage Required)"

@app.post("/api/sos-alert")
def receive_crash_alert(alert: CrashAlert):
    # Find nearest available 108 ambulance
    nearest_amb = min(
        AMBULANCE_FLEET,
        key=lambda amb: calculate_distance_km(alert.latitude, alert.longitude, amb["lat"], amb["lon"])
    )
    distance = round(calculate_distance_km(alert.latitude, alert.longitude, nearest_amb["lat"], nearest_amb["lon"]), 2)
    eta_mins = max(2, round((distance / 50.0) * 60))  # Assuming 50 km/h emergency speed

    dispatch_record = {
        "alert_id": f"PZ-{len(active_alerts) + 101}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "rider_name": alert.rider_name,
        "blood_group": alert.blood_group,
        "emergency_contact": alert.emergency_contact,
        "location": {"lat": alert.latitude, "lon": alert.longitude},
        "telemetry": {
            "g_force": alert.impact_g_force,
            "speed_kmh": alert.speed_before_crash_kmh,
            "acoustic_db": alert.acoustic_db,
            "relay_mode": alert.relay_mode,
        },
        "trauma_triage": predict_trauma_severity(alert.impact_g_force, alert.speed_before_crash_kmh),
        "assigned_ambulance": {
            "unit_id": nearest_amb["id"],
            "hospital_base": nearest_amb["base"],
            "distance_km": distance,
            "eta_minutes": eta_mins,
        },
        "status": "DISPATCHED"
    }
    active_alerts.insert(0, dispatch_record)
    return {"message": "Autonomous Dispatch Triggered", "dispatch": dispatch_record}

@app.get("/api/alerts")
def get_all_alerts():
    return {"alerts": active_alerts}

@app.post("/api/clear")
def clear_alerts():
    active_alerts.clear()
    return {"message": "Dashboard cleared"}
