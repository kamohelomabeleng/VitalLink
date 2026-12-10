# ingestion_service/main.py

from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, timezone
import threading
import time
from vitals_generator.config import PATIENT_PROFILES
from alert_engine.engine import process_reading

app = Flask(__name__)
CORS(app) 

history_readings = {}
active_alerts = {} 
alert_history = [] 

def trigger_escalation(patient_id, alert_id):
    """Waits 120 seconds. If the alert is still unacknowledged, escalate."""
    time.sleep(120) 
    for alert in alert_history:
        if alert["id"] == alert_id and not alert["acknowledged"]:
            alert["escalated"] = True
            print(f"\n🚨🚨 [ESCALATION] Alert for {patient_id} unacknowledged for 2 minutes! Notifying backup nurse...\n", flush=True)

@app.route("/api/vitals", methods=["POST"])
def ingest_vitals():
    data = request.get_json()
    if not data:
        return jsonify({"status": "error"}), 400

    patient_id = data.get('patient_id')
    
    # 1. Update history for charts
    if patient_id not in history_readings:
        history_readings[patient_id] = []
    history_readings[patient_id].append(data)
    if len(history_readings[patient_id]) > 20:
        history_readings[patient_id].pop(0)

    # 2. Check for alert conditions
    is_hr_alert = data.get('heart_rate', 0) > 120
    is_spo2_alert = data.get('spo2', 100) < 90
    is_alerting = is_hr_alert or is_spo2_alert
    
    if is_alerting and patient_id not in active_alerts:
        alert_type = "TACHYCARDIA" if is_hr_alert else "DESATURATION"
        alert_val = data.get('heart_rate') if is_hr_alert else data.get('spo2')
        
        alert_record = {
            "id": len(alert_history) + 1,
            "patient_id": patient_id,
            "device_id": data.get('device_id'),
            "type": alert_type,
            "value": alert_val,
            "timestamp": datetime.now(timezone.utc).strftime("%H:%M:%S"),
            "acknowledged": False,
            "escalated": False
        }
        active_alerts[patient_id] = alert_record
        alert_history.append(alert_record)
        
        # --- MOCK SMS NOTIFICATION ---
        print("\n" + "="*50)
        print(f"📱 MOCK SMS SENT TO NURSE")
        print(f"   Patient: {patient_id} ({data.get('device_id')})")
        print(f"   Alert:   {alert_type} - Value: {alert_val}")
        print(f"   Time:    {alert_record['timestamp']}")
        print("="*50 + "\n", flush=True)
        
        thread = threading.Thread(target=trigger_escalation, args=(patient_id, alert_record["id"]))
        thread.daemon = True
        thread.start()

    # If patient recovers, clear active alert
    elif not is_alerting and patient_id in active_alerts:
        del active_alerts[patient_id]

    # Pass to Alert Engine
    if patient_id in PATIENT_PROFILES:
        process_reading(data, PATIENT_PROFILES[patient_id])
    
    return jsonify({"status": "success"}), 200

@app.route("/api/dashboard", methods=["GET"])
def get_dashboard_data():
    return jsonify({
        "history": history_readings,
        "active_alerts": active_alerts,
        "alert_history": alert_history[-5:]
    })

@app.route("/api/acknowledge/<int:alert_id>", methods=["POST"])
def acknowledge_alert(alert_id):
    for alert in alert_history:
        if alert["id"] == alert_id:
            alert["acknowledged"] = True
            alert["ack_time"] = datetime.now(timezone.utc).strftime("%H:%M:%S")
            if alert["patient_id"] in active_alerts:
                del active_alerts[alert["patient_id"]]
            print(f"✅ [ACKNOWLEDGED] Nurse acknowledged alert {alert_id}\n", flush=True)
            return jsonify({"status": "success"}), 200
    return jsonify({"status": "error"}), 404

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True, use_reloader=False)