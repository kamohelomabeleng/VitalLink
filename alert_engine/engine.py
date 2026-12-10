# alert_engine/engine.py

from datetime import datetime, timezone

patient_states = {}

def log_alert(patient_id, alert_type, message, value):
    """Prints a beautifully formatted alert to the console."""
    timestamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
    print(f"\n🚨 [{timestamp}] ALERT TRIGGERED: {patient_id} | {alert_type}")
    print(f"   Message: {message}")
    print(f"   Value: {value}\n")

def process_reading(reading, thresholds):
    patient_id = reading.get("patient_id")
    hr = reading.get("heart_rate")
    spo2 = reading.get("spo2")
    
    if not patient_id or hr is None or spo2 is None:
        return

    if patient_id not in patient_states:
        patient_states[patient_id] = {
            "hr_breaches": 0, 
            "spo2_breaches": 0,
            "last_hr": hr,
            "last_time": datetime.now(timezone.utc)
        }

    state = patient_states[patient_id]

    # --- HEART RATE SUSTAINED BREACH ---
    if hr > thresholds["hr_threshold"]:
        state["hr_breaches"] += 1
        if state["hr_breaches"] == 3:
            log_alert(patient_id, "TACHYCARDIA", f"HR > {thresholds['hr_threshold']} for 3 readings", hr)
    else:
        state["hr_breaches"] = 0

    # --- SPO2 SUSTAINED BREACH ---
    if spo2 < thresholds["spo2_threshold"]:
        state["spo2_breaches"] += 1
        if state["spo2_breaches"] == 3:
            log_alert(patient_id, "DESATURATION", f"SpO2 < {thresholds['spo2_threshold']} for 3 readings", spo2)
    else:
        state["spo2_breaches"] = 0

    # --- RATE OF CHANGE LOGIC ---
    current_time = datetime.now(timezone.utc)
    time_diff = (current_time - state["last_time"]).total_seconds()
    
    # Check if HR has dropped more than 20 BPM in roughly 10 seconds
    if time_diff >= 8 and time_diff <= 12: # Give a small window
        hr_diff = state["last_hr"] - hr
        if hr_diff >= 20:
            log_alert(patient_id, "RAPID DETERIORATION", f"HR dropped by {hr_diff} BPM in {int(time_diff)}s", hr)
    
    # Update state for next time
    state["last_hr"] = hr
    state["last_time"] = current_time