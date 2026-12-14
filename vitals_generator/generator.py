import time
import json
import random
from datetime import datetime
from pathlib import Path
from vitals_generator.config import PATIENT_PROFILES
from vitals_generator.models import RandomWalkVital

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)
GROUND_TRUTH_FILE = OUTPUT_DIR / "ground_truth.jsonl"

trackers = {}
for patient_id, profile in PATIENT_PROFILES.items():
    trackers[patient_id] = {
        "hr": RandomWalkVital(*profile["hr_baseline"]),
        "spo2": RandomWalkVital(*profile["spo2_baseline"], max_step=0.5, is_float=True),
        "bed_id": profile["bed_id"],
        "is_alerting": False, 
        "event_type": None
    }

# GLOBAL LOCK: Tracks if ANY bed is currently in an alert state
GLOBAL_ACTIVE_ALERT = False
COUNTDOWN = 0 
TARGET_BED = None

def get_timestamp():
    return datetime.now().isoformat(timespec="milliseconds")

def log_ground_truth(event_type, patient_id, timestamp, details):
    log_entry = {
        "event_type": event_type,
        "patient_id": patient_id,
        "timestamp": timestamp,
        "details": details
    }
    with open(GROUND_TRUTH_FILE, "a") as f:
        f.write(json.dumps(log_entry) + "\n")
    print(f"🚨 [GROUND TRUTH] Logged {event_type} for {patient_id}")

def reset_alert_state():
    """Called by the main loop to clear the active alert when acknowledged"""
    global GLOBAL_ACTIVE_ALERT, COUNTDOWN, TARGET_BED
    GLOBAL_ACTIVE_ALERT = False
    TARGET_BED = None
    COUNTDOWN = random.randint(3, 5) # Start a new 6-10 second countdown
    for tracker in trackers.values():
        tracker["is_alerting"] = False
        tracker["event_type"] = None

def generate_reading(patient_id, tracker):
    global GLOBAL_ACTIVE_ALERT, COUNTDOWN, TARGET_BED
    
    timestamp = get_timestamp()
    hr_val = tracker["hr"].generate_next()
    spo2_val = tracker["spo2"].generate_next()

    # 1. If this bed is the active alert, keep it in the bad state
    if tracker["is_alerting"]:
        if tracker["event_type"] == "tachycardia":
            hr_val = 130
        else:
            spo2_val = 85.0

    # 2. If NO bed is currently alerting, handle the countdown and triggering
    elif not GLOBAL_ACTIVE_ALERT:
        # Only P_1001 (Bed 1) and P_1002 (Bed 2) can fire
        if patient_id in ["P_1001", "P_1002"]:
            COUNTDOWN -= 1
            
            # If countdown hits 0, it's time to pick a target bed
            if COUNTDOWN <= 0:
                if TARGET_BED is None:
                    # Randomly pick Bed 1 or Bed 2 as the target for this event
                    TARGET_BED = random.choice(["P_1001", "P_1002"])

                # If this bed is the chosen target, fire the event!
                if patient_id == TARGET_BED:
                    GLOBAL_ACTIVE_ALERT = True
                    tracker["is_alerting"] = True
                    tracker["event_type"] = random.choice(["tachycardia", "desaturation"])
                    
                    log_ground_truth(tracker["event_type"], patient_id, timestamp, {"injected": True})
                    
                    if tracker["event_type"] == "tachycardia":
                        hr_val = 130
                    else:
                        spo2_val = 85.0

    reading = {
        "device_id": tracker["bed_id"],
        "patient_id": patient_id,
        "heart_rate": hr_val,
        "spo2": spo2_val,
        "timestamp": timestamp
    }

    return json.dumps(reading)

def main():
    global COUNTDOWN
    
    print("🟢 VitalLink Generator Started. Press Ctrl+C to stop.\n")
    print("-" * 50)
    
    COUNTDOWN = random.randint(3, 5)
    
    buffer = [] 
    
    try:
        while True:
            for patient_id, tracker in trackers.items():
                reading_json = generate_reading(patient_id, tracker)
                buffer.append(reading_json)
                
                new_buffer = []
                for payload in buffer:
                    try:
                        import urllib.request
                        
                        # Check if the active alert has been acknowledged on the dashboard
                        if GLOBAL_ACTIVE_ALERT:
                            check_req = urllib.request.Request("http://127.0.0.1:8000/api/check_alert")
                            with urllib.request.urlopen(check_req, timeout=2) as response:
                                res_data = json.loads(response.read().decode())
                                if not res_data.get("active"):
                                    reset_alert_state()

                        req = urllib.request.Request(
                            "http://127.0.0.1:8000/api/vitals",
                            data=payload.encode('utf-8'),
                            headers={'Content-Type': 'application/json'}
                        )
                        with urllib.request.urlopen(req, timeout=2) as response:
                            pass 
                    except Exception as e:
                        new_buffer.append(payload)
                        print(f"⚠️ [BUFFERING] Holding {len(new_buffer)} readings...", flush=True)
                
                buffer = new_buffer 
            
            print("-" * 50)
            time.sleep(2) 
            
    except KeyboardInterrupt:
        print("\n🔴 Generator stopped by user.")

if __name__ == "__main__":
    main()