import { useState, useEffect } from 'react';
import './index.css';

function App() {
  const [readings, setReadings] = useState({});

  // Fetch data from the Python backend every 2 seconds
  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await fetch('http://127.0.0.1:8000/api/dashboard');
        const data = await response.json();
        setReadings(data);
      } catch (error) {
        console.error("Error fetching data:", error);
      }
    };

    // Fetch immediately, then every 2 seconds
    fetchData();
    const interval = setInterval(fetchData, 2000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="dashboard-container">
      <div className="header">
        <h1>🏥 VitalLink Dashboard</h1>
        <h2>Ward 3A - Live Monitor</h2>
      </div>

      <div className="beds-grid">
        {Object.values(readings).map((reading) => {
          // Check if this reading is currently in an alert state
          // (For simplicity, we consider HR > 120 or SpO2 < 90 as an alert for the UI)
          const isAlert = reading.heart_rate > 120 || reading.spo2 < 90;

          return (
            <div key={reading.patient_id} className={`bed-card ${isAlert ? 'alert' : ''}`}>
              <h3>{reading.device_id} ({reading.patient_id})</h3>
              
              <div className="vital-row">
                <span>❤️ Heart Rate:</span>
                <span className="vital-value">{reading.heart_rate} BPM</span>
              </div>
              
              <div className="vital-row">
                <span>🫁 SpO2:</span>
                <span className="vital-value">{reading.spo2} %</span>
              </div>

              <div className="vital-row" style={{ fontSize: '0.8rem', color: '#888' }}>
                <span>Last Update:</span>
                <span>{new Date(reading.timestamp).toLocaleTimeString()}</span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default App;