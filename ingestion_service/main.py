# ingestion_service/main.py

from flask import Flask, request, jsonify
from datetime import datetime, timezone
from vitals_generator.config import PATIENT_PROFILES
from alert_engine.engine import process_reading

app = Flask(__name__)

@app.route("/api/vitals", methods=["POST"])
def ingest_vitals():
    data = request.get_json()
    
    if not data:
        return jsonify({"status": "error", "message": "No JSON received"}), 400

    ingestion_time = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    patient_id = data.get('patient_id')
    
    # Print the ingestion log
    print(f"[{ingestion_time}] 📥 INGESTED: {data.get('device_id')} | HR: {data.get('heart_rate')} | SpO2: {data.get('spo2')}", flush=True)
    
    # Pass the reading to the Alert Engine
    if patient_id in PATIENT_PROFILES:
        thresholds = PATIENT_PROFILES[patient_id]
        process_reading(data, thresholds)
    
    return jsonify({
        "status": "success",
        "message": f"Data received for {patient_id}",
        "ingestion_timestamp": ingestion_time
    }), 200

@app.route("/", methods=["GET"])
def root():
    return jsonify({"message": "VitalLink Ingestion Service is running!"})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True, use_reloader=False)