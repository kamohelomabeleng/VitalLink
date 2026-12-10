# ingestion_service/main.py

from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, timezone
from vitals_generator.config import PATIENT_PROFILES
from alert_engine.engine import process_reading

app = Flask(__name__)
CORS(app) 

# Store the history of readings for each patient (max 20 data points)
# Structure: { "P_1001": [ {"heart_rate": 75, "spo2": 98}, {...} ] }
history_readings = {}

@app.route("/api/vitals", methods=["POST"])
def ingest_vitals():
    data = request.get_json()
    if not data:
        return jsonify({"status": "error"}), 400

    patient_id = data.get('patient_id')
    
    # Initialize history list for new patients
    if patient_id not in history_readings:
        history_readings[patient_id] = []
    
    # Add the new reading to history
    history_readings[patient_id].append(data)
    
    # Keep only the last 20 readings to prevent memory bloat
    if len(history_readings[patient_id]) > 20:
        history_readings[patient_id].pop(0)

    print(f"[{data.get('timestamp')}] 📥 INGESTED: {data.get('device_id')} | HR: {data.get('heart_rate')} | SpO2: {data.get('spo2')}", flush=True)
    
    # Pass to Alert Engine
    if patient_id in PATIENT_PROFILES:
        process_reading(data, PATIENT_PROFILES[patient_id])
    
    return jsonify({"status": "success"}), 200

@app.route("/api/dashboard", methods=["GET"])
def get_dashboard_data():
    """Returns the history of readings for all patients."""
    return jsonify(history_readings)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True, use_reloader=False)