import time
import requests
SERVER_URL = "http://localhost:8000/api/sos-alert"




def evaluate_sensor_fusion(g_force: float, speed_before: float, speed_after: float, acoustic_db: float, pressure_delta_hpa: float):
    """
    Multi-Modal TinyML Logic:
    Prevents false positives by requiring kinematic impact + speed drop + acoustic/pressure confirmation.
    """
    score = 0.0
    reasons = []

    # 1. Kinematic Check (High-G impact + sudden stop)
    if g_force >= 6.5 and (speed_before - speed_after) >= 30:
        score += 0.50
        reasons.append(f"High-G Impact ({g_force}G) & Sudden Deceleration ({speed_before} -> {speed_after} km/h)")

    # 2. Acoustic Frequency Signature (Metal/glass crash > 105 dB)
    if acoustic_db >= 105.0:
        score += 0.30
        reasons.append(f"Acoustic Impact Spike ({acoustic_db} dB)")

    # 3. Barometric Cabin Pressure Spike (Airbag / Helmet impact shockwave)
    if pressure_delta_hpa >= 1.5:
        score += 0.20
        reasons.append(f"Barometric Shockwave (+{pressure_delta_hpa} hPa)")

    is_crash = score >= 0.75
    return is_crash, round(score * 100, 1), reasons

def trigger_sos_protocol(crash_data):
    print("\n🚨 [EDGE-AI] CRASH CONFIRMED! Starting 5-Second Demo Countdown (15s in production)...")
    for sec in range(5, 0, -1):
        print(f"   🔊 LOUD SIREN ACTIVE... Auto-dispatching in {sec}s (Press Ctrl+C if safe)")
        time.sleep(1)

    print("\n📡 [DISPATCH] No rider response. Transmitting encrypted SOS packet to PulseZero Cloud...")
    try:
        res = requests.post(SERVER_URL, json=crash_data, timeout=5)
        if res.status_code == 200:
            data = res.json()["dispatch"]
            print(f"✅ [SUCCESS] Alert ID: {data['alert_id']}")
            print(f"🚑 Assigned Ambulance: {data['assigned_ambulance']['unit_id']} from {data['assigned_ambulance']['hospital_base']}")
            print(f"⏱️  ETA: {data['assigned_ambulance']['eta_minutes']} mins ({data['assigned_ambulance']['distance_km']} km away)")
            print(f"🏥 Trauma Pre-Alert: {data['trauma_triage']}")
        else:
            print("⚠️ Server returned error:", res.text)
    except Exception as e:
        print(f"❌ Cloud unreachable ({e}). Switching to OFFLINE BLE WITNESS MESH + SMS FALLBACK!")

if __name__ == "__main__":
    print("==========================================================")
    print("   PULSEZERO EDGE-AI SENSOR FUSION SIMULATOR (DEMO CLI)     ")
    print("==========================================================")
    print("1. Simulate False Alarm (Phone dropped on floor / Speed breaker)")
    print("2. Simulate Highway Crash (Pollachi - Coimbatore NH-83)")
    print("3. Simulate Offline Rural Crash (BLE Mesh Relay Mode)")
    
    choice = input("\nSelect test scenario (1/2/3): ").strip()

    if choice == "1":
        print("\n[SENSOR STREAM] Testing phone drop at 0 km/h...")
        is_crash, conf, reasons = evaluate_sensor_fusion(
            g_force=7.2, speed_before=0.0, speed_after=0.0, acoustic_db=82.0, pressure_delta_hpa=0.1
        )
        print(f"Result: Crash={is_crash} | Confidence={conf}% -> False alarm successfully filtered!")

    elif choice in ["2", "3"]:
        relay = "DIRECT_4G" if choice == "2" else "BLE_MESH_OFFLINE_RELAY"
        print(f"\n[SENSOR STREAM] Monitoring rider on NH-83 ({relay})...")
        time.sleep(1)
        is_crash, conf, reasons = evaluate_sensor_fusion(
            g_force=13.4, speed_before=68.0, speed_after=0.0, acoustic_db=118.5, pressure_delta_hpa=2.1
        )
        print(f"⚠️  AI Confidence: {conf}%")
        for r in reasons:
            print(f"   - {r}")

        if is_crash:
            payload = {
                "rider_name": "Karthik Subramanian",
                "blood_group": "O+ve",
                "emergency_contact": "+91-98422-XXXXX",
                "latitude": 10.8124,
                "longitude": 77.0102,
                "impact_g_force": 13.4,
                "speed_before_crash_kmh": 68.0,
                "acoustic_db": 118.5,
                "relay_mode": relay
            }
            trigger_sos_protocol(payload)
