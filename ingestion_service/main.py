from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime
import threading
import time
from database import SessionLocal, VitalReading, Alert, init_db
from vitals_generator.config import PATIENT_PROFILES
from alert_engine.engine import process_reading

app = Flask(__name__)
CORS(app) 

init_db()

active_alerts = {} 

def trigger_escalation(patient_id, alert_id):
    time.sleep(120) 
    db = SessionLocal()
    try:
        alert = db.query(Alert).filter(Alert.id == alert_id).first()
        if alert and not alert.acknowledged:
            alert.escalated = True
            db.commit()
            print(f"\n🚨🚨 [ESCALATION] Alert for {patient_id} unacknowledged for 2 minutes!\n", flush=True)
    finally:
        db.close()

@app.route("/api/vitals", methods=["POST"])
def ingest_vitals():
    data = request.get_json()
    if not data:
        return jsonify({"status": "error"}), 400

    patient_id = data.get('patient_id')
    
    db = SessionLocal()
    try:
        new_reading = VitalReading(
            patient_id=patient_id,
            device_id=data.get('device_id'),
            heart_rate=data.get('heart_rate'),
            spo2=data.get('spo2'),
            timestamp=data.get('timestamp')
        )
        db.add(new_reading)
        db.commit()

        print(f"📥 INGESTED: {data.get('device_id')} | HR: {data.get('heart_rate')} | SpO2: {data.get('spo2')}", flush=True)
        
        is_hr_alert = data.get('heart_rate', 0) > 120
        is_spo2_alert = data.get('spo2', 100) < 90
        is_alerting = is_hr_alert or is_spo2_alert
        
        if is_alerting and patient_id not in active_alerts:
            # LOCK IT IMMEDIATELY to prevent duplicates from rapid-fire readings
            active_alerts[patient_id] = "PENDING" 
            
            alert_type = "TACHYCARDIA" if is_hr_alert else "DESATURATION"
            alert_val = data.get('heart_rate') if is_hr_alert else data.get('spo2')
            
            new_alert = Alert(
                patient_id=patient_id,
                device_id=data.get('device_id'),
                alert_type=alert_type,
                value=alert_val,
                timestamp=datetime.now().strftime("%H:%M:%S"),
                acknowledged=False,
                escalated=False
            )
            db.add(new_alert)
            db.commit()
            db.refresh(new_alert)
            
            # Update the lock with the actual DB id
            active_alerts[patient_id] = new_alert.id
            
            print("\n" + "="*50)
            print(f"📱 MOCK SMS SENT TO NURSE")
            print(f"   Patient: {patient_id} ({data.get('device_id')})")
            print(f"   Alert:   {alert_type} - Value: {alert_val}")
            print("="*50 + "\n", flush=True)
            
            thread = threading.Thread(target=trigger_escalation, args=(patient_id, new_alert.id))
            thread.daemon = True
            thread.start()

        if patient_id in PATIENT_PROFILES:
            process_reading(data, PATIENT_PROFILES[patient_id])
            
    except Exception as e:
        print(f"\n❌ DATABASE ERROR: {e}\n", flush=True)
        db.rollback()
    finally:
        db.close()
    
    return jsonify({"status": "success"}), 200

@app.route("/api/check_alert", methods=["GET"])
def check_alert():
    # Tells the generator if there is currently an active unacknowledged alert
    return jsonify({"active": len(active_alerts) > 0})

@app.route("/api/dashboard", methods=["GET"])
def get_dashboard_data():
    db = SessionLocal()
    try:
        patients = ["P_1001", "P_1002", "P_1003"]
        history = {}
        for p_id in patients:
            readings = db.query(VitalReading).filter(VitalReading.patient_id == p_id).order_by(VitalReading.id.desc()).limit(20).all()
            history[p_id] = [{"heart_rate": r.heart_rate, "spo2": r.spo2, "timestamp": r.timestamp, "device_id": r.device_id} for r in reversed(readings)]

        recent_alerts = db.query(Alert).order_by(Alert.id.desc()).all()
        alert_history = [{
            "id": a.id, "patient_id": a.patient_id, "device_id": a.device_id, 
            "type": a.alert_type, "value": a.value, "timestamp": a.timestamp,
            "acknowledged": a.acknowledged, "ack_time": a.ack_time, "escalated": a.escalated
        } for a in recent_alerts]

        return jsonify({
            "history": history,
            "active_alerts": active_alerts,
            "alert_history": alert_history
        })
    finally:
        db.close()

@app.route("/api/acknowledge/<int:alert_id>", methods=["POST"])
def acknowledge_alert(alert_id):
    db = SessionLocal()
    try:
        alert = db.query(Alert).filter(Alert.id == alert_id).first()
        if alert:
            alert.acknowledged = True
            alert.ack_time = datetime.now().strftime("%H:%M:%S")
            db.commit()
            
            if alert.patient_id in active_alerts:
                del active_alerts[alert.patient_id]
                
            print(f"✅ [ACKNOWLEDGED] Nurse acknowledged alert {alert_id}\n", flush=True)
            return jsonify({"status": "success"}), 200
        return jsonify({"status": "error"}), 404
    finally:
        db.close()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True, use_reloader=False)
