# alert_engine/engine.py

from datetime import datetime, timezone

# This dictionary keeps track of how many consecutive bad readings we've seen per patient.
# Structure: { "P_1001": { "hr_breaches": 0, "spo2_breaches": 0 } }
patient_states = {}

def log_alert(patient_id, alert_type, message, value):
    """Prints a beautifully formatted alert to the console."""
    timestamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
    print(f"\n🚨 [{timestamp}] ALERT TRIGGERED: {patient_id} | {alert_type}")
    print(f"   Message: {message}")
    print(f"   Value: {value}\n")

def process_reading(reading, thresholds):
    """
    Evaluates a single reading against the thresholds.
    Implements Sustained-Breach logic (N consecutive readings).
    """
    patient_id = reading.get("patient_id")
    hr = reading.get("heart_rate")
    spo2 = reading.get("spo2")
    
    if not patient_id or hr is None or spo2 is None:
        return

    # Initialize state for new patients
    if patient_id not in patient_states:
        patient_states[patient_id] = {"hr_breaches": 0, "spo2_breaches": 0}

    state = patient_states[patient_id]

    # --- HEART RATE LOGIC ---
    if hr > thresholds["hr_threshold"]:
        state["hr_breaches"] += 1
        # Sustained Breach: Trigger only after 3 consecutive high readings
        if state["hr_breaches"] == 3:
            log_alert(patient_id, "TACHYCARDIA", f"HR > {thresholds['hr_threshold']} for 3 readings", hr)
    else:
        # Reset the counter if the reading goes back to normal
        state["hr_breaches"] = 0

    # --- SPO2 LOGIC ---
    if spo2 < thresholds["spo2_threshold"]:
        state["spo2_breaches"] += 1
        # Sustained Breach: Trigger only after 3 consecutive low readings
        if state["spo2_breaches"] == 3:
            log_alert(patient_id, "DESATURATION", f"SpO2 < {thresholds['spo2_threshold']} for 3 readings", spo2)
    else:
        state["spo2_breaches"] = 0

# --- TESTING THE ENGINE LOCALLY ---
if __name__ == "__main__":
    from vitals_generator.config import PATIENT_PROFILES
    
    print("🧠 Alert Engine Logic Test")
    print("Simulating 5 readings for P_1001 (Normal HR threshold is 100)...")
    
    # Grab the thresholds for P_1001
    p1001_thresholds = PATIENT_PROFILES["P_1001"]
    
    # Simulate 5 readings where the heart rate is too high (110)
    # Only the 3rd reading should trigger the alert.
    for i in range(1, 6):
        fake_reading = {
            "patient_id": "P_1001",
            "heart_rate": 110, # Too high!
            "spo2": 98
        }
        print(f"Reading {i}: HR={fake_reading['heart_rate']}")
        process_reading(fake_reading, p1001_thresholds)