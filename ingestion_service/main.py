# ingestion_service/main.py

from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, timezone
from vitals_generator.config import PATIENT_PROFILES
from alert_engine.engine import process_reading

app = Flask(__name__)
CORS(app) # Allows React (port 5173) to talk to Flask (port 8000)

# Store the latest reading for each patient in memory
latest_readings = {}

@app.route("/api/vitals", methods=["POST"])
def ingest_vitals():
    data = request.get_json()
    
    if not data:
        return jsonify({"status": "error", "message": "No JSON received"}), 400

    patient_id = data.get('patient_id')
    
    # Save to memory for the dashboard to fetch
    latest_readings[patient_id] = data
    
    # Print the ingestion log
    print(f"[{data.get('timestamp')}] 📥 INGESTED: {data.get('device_id')} | HR: {data.get('heart_rate')} | SpO2: {data.get('spo2')}", flush=True)
    
    # Pass to Alert Engine
    if patient_id in PATIENT_PROFILES:
        thresholds = PATIENT_PROFILES[patient_id]
        process_reading(data, thresholds)
    
    return jsonify({"status": "success"}), 200

@app.route("/api/dashboard", methods=["GET"])
def get_dashboard_data():
    """Endpoint for the frontend to fetch the latest data"""
    return jsonify(latest_readings)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True, use_reloader=False)