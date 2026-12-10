import time
import json
import random
from datetime import datetime, timezone
from pathlib import Path
from vitals_generator.config import PATIENT_PROFILES
from vitals_generator.models import RandomWalkVital

# Setup output directory for ground truth log
OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)
GROUND_TRUTH_FILE = OUTPUT_DIR / "ground_truth.jsonl"

# Initialize trackers for each patient based on their config
trackers = {}
for patient_id, profile in PATIENT_PROFILES.items():
    trackers[patient_id] = {
        "hr": RandomWalkVital(*profile["hr_baseline"]),
        "spo2": RandomWalkVital(*profile["spo2_baseline"], max_step=0.5, is_float=True),
        "bed_id": profile["bed_id"]
    }

def get_timestamp():
    """Returns current UTC time in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

def log_ground_truth(event_type, patient_id, timestamp, details):
    """Writes an injected anomaly to the ground truth log."""
    log_entry = {
        "event_type": event_type,
        "patient_id": patient_id,
        "timestamp": timestamp,
        "details": details
    }
    with open(GROUND_TRUTH_FILE, "a") as f:
        f.write(json.dumps(log_entry) + "\n")
    print(f"🚨 [GROUND TRUTH] Logged {event_type} for {patient_id}")

def generate_reading(patient_id, tracker):
    """Creates a single JSON reading for a patient."""
    timestamp = get_timestamp()
    hr_val = tracker["hr"].generate_next()
    spo2_val = tracker["spo2"].generate_next()

    # FOR DEMO: P_1001 gets an anomaly every ~10 seconds
    if patient_id == "P_1001":
        if "demo_counter" not in tracker:
            tracker["demo_counter"] = 0
            
        # Readings 0-4 are normal (10 seconds). Readings 5-8 are the anomaly (8 seconds).
        if tracker["demo_counter"] >= 5 and tracker["demo_counter"] < 9:
            hr_val = 130
            log_ground_truth("tachycardia", patient_id, timestamp, {"injected_hr": hr_val})
        
        tracker["demo_counter"] += 1
        
        # Reset the counter after the anomaly finishes
        if tracker["demo_counter"] >= 9:
            tracker["demo_counter"] = 0

    reading = {
        "device_id": tracker["bed_id"],
        "patient_id": patient_id,
        "heart_rate": hr_val,
        "spo2": spo2_val,
        "timestamp": timestamp
    }
    return json.dumps(reading)

def main():
    print("🟢 VitalLink Generator Started. Press Ctrl+C to stop.\n")
    print(f"Writing ground truth to: {GROUND_TRUTH_FILE}")
    print("-" * 50)
    
    try:
        while True:
            for patient_id, tracker in trackers.items():
                reading_json = generate_reading(patient_id, tracker)
                
                # Send the data to the Ingestion Service
                try:
                    import urllib.request
                    req = urllib.request.Request(
                        "http://127.0.0.1:8000/api/vitals",
                        data=reading_json.encode('utf-8'),
                        headers={'Content-Type': 'application/json'}
                    )
                    with urllib.request.urlopen(req) as response:
                        pass # Fire and forget
                except Exception as e:
                    print(f"❌ Failed to send to ingestion: {e}")
            
            print("-" * 50)
            time.sleep(2) # Wait 2 seconds before the next round
            
    except KeyboardInterrupt:
        print("\n🔴 Generator stopped by user.")

if __name__ == "__main__":
    main()
