# ingestion_service/main.py

from flask import Flask, request, jsonify
from datetime import datetime, timezone

app = Flask(__name__)

@app.route("/api/vitals", methods=["POST"])
def ingest_vitals():
    # Get the JSON data sent by the generator
    data = request.get_json()
    
    if not data:
        return jsonify({"status": "error", "message": "No JSON received"}), 400

    # Generate the ingestion timestamp (server-side)
    ingestion_time = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    
    # Log it to the console
    print(f"[{ingestion_time}] 📥 INGESTED: {data.get('device_id')} | HR: {data.get('heart_rate')} | SpO2: {data.get('spo2')}", flush=True)
    
    # Return success
    return jsonify({
        "status": "success",
        "message": f"Data received for {data.get('patient_id')}",
        "ingestion_timestamp": ingestion_time
    }), 200

@app.route("/", methods=["GET"])
def root():
    return jsonify({"message": "VitalLink Ingestion Service is running!"})

if __name__ == "__main__":
    # Run the Flask development server
    app.run(host="127.0.0.1", port=8000, debug=True, use_reloader=False)
