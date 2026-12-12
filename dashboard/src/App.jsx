import { useState, useEffect, useRef } from 'react';
import { Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler
} from 'chart.js';
import './index.css';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Filler);

function App() {
  const [data, setData] = useState({ history: {}, active_alerts: {}, alert_history: [] });
  const [toast, setToast] = useState(null);
  const audioContextRef = useRef(null);
  const alarmIntervalRef = useRef(null);

  // Initialize Audio Context on first click
  const initAudio = () => {
    if (!audioContextRef.current) {
      audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (audioContextRef.current.state === 'suspended') {
      audioContextRef.current.resume();
    }
  };

  // The beep sound
  const playBeep = () => {
    if (!audioContextRef.current) return;
    const osc = audioContextRef.current.createOscillator();
    const gain = audioContextRef.current.createGain();
    osc.type = 'square';
    osc.frequency.value = 880;
    gain.gain.setValueAtTime(0.1, audioContextRef.current.currentTime);
    osc.connect(gain);
    gain.connect(audioContextRef.current.destination);
    osc.start();
    osc.stop(audioContextRef.current.currentTime + 0.3);
  };

  // Fetch data every 2 seconds
  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await fetch('http://127.0.0.1:8000/api/dashboard');
        const json = await response.json();
        setData(json);
      } catch (error) {
        console.error("Error fetching data:", error);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 2000);
    return () => clearInterval(interval);
  }, []);

  // Alarm Logic (Runs whenever alerts change)
  useEffect(() => {
    const hasActiveAlerts = Object.keys(data.active_alerts).length > 0;

    if (hasActiveAlerts) {
      // If there are active alerts, beep every second
      if (!alarmIntervalRef.current) {
        alarmIntervalRef.current = setInterval(() => {
          playBeep();
        }, 1000); // Beep every 1 second
      }
    } else {
      // If no active alerts, stop the alarm
      if (alarmIntervalRef.current) {
        clearInterval(alarmIntervalRef.current);
        alarmIntervalRef.current = null;
      }
    }
  }, [data.active_alerts]);

const handleAcknowledge = async (alertId) => {
  try {
    await fetch(`http://127.0.0.1:8000/api/acknowledge/${alertId}`, { method: 'POST' });
    setToast("✅ Alert Acknowledged Successfully");
    setTimeout(() => setToast(null), 3000); // Hide after 3 seconds
  } catch (error) {
    console.error("Failed to acknowledge", error);
  }
};

  const renderSparkline = (dataPoints, color, min, max) => {
    const points = dataPoints.length > 0 ? dataPoints : [0, 0]; 
    const chartData = {
      labels: points.map((_, i) => i),
      datasets: [{
        data: points,
        borderColor: color,
        backgroundColor: `${color}22`,
        fill: true,
        tension: 0, 
        pointRadius: 0,
        borderWidth: 2,
      }]
    };
    const chartOptions = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: { enabled: false } },
      scales: { 
        x: { display: false }, 
        y: { display: false, min: min, max: max } 
      },
      animation: false 
    };
    return <Line data={chartData} options={chartOptions} />;
  };

  return (
    <div className="dashboard-container" onClick={initAudio}>
      <div className="header">
        <h1>🫀 VitalLink Monitor</h1>
        <h2>Ward 3A — Bedside Patient Care</h2>
      </div>

      <div className="main-layout">
        {/* Left Side: Patient Cards */}
        <div className="beds-grid">
          {Object.entries(data.history).map(([patientId, readings]) => {
            if (readings.length === 0) return null;
            
            const latest = readings[readings.length - 1];
            const activeAlert = data.active_alerts[patientId];
            const isHrAlert = latest.heart_rate > 120;
            const isSpo2Alert = latest.spo2 < 90;
            const isAlert = activeAlert !== undefined;

            const hrHistory = readings.map(r => r.heart_rate);
            const spo2History = readings.map(r => r.spo2);

            return (
              <div key={patientId} className={`bed-card ${isAlert ? 'alert' : ''}`}>
                <h3>
                  {latest.device_id}
                  <span className="patient-id">{patientId}</span>
                </h3>
                
                {activeAlert && (
                  <div style={{ marginBottom: '1rem', textAlign: 'center' }}>
                    <button 
                      onClick={() => handleAcknowledge(activeAlert)}
                      onMouseOver={(e) => e.target.style.backgroundColor = '#ff5c88'}
                      onMouseOut={(e) => e.target.style.backgroundColor = '#ff3366'}
                      style={{
                        padding: '10px 20px', 
                        backgroundColor: '#ff3366',
                        color: 'white', border: 'none', borderRadius: '5px', cursor: 'pointer',
                        fontWeight: 'bold', width: '100%', transition: 'background-color 0.2s'
                      }}
                    >
                      🚨 ACKNOWLEDGE ALERT
                    </button>
                  </div>
                )}
                
                <div className="vital-section">
                  <div className="vital-header">
                    <span className="vital-label">Heart Rate (BPM)</span>
                    <span className={`vital-value ${isHrAlert ? 'danger' : 'normal-hr'}`}>
                      {latest.heart_rate}
                    </span>
                  </div>
                  <div className="chart-container">
                    {renderSparkline(hrHistory, isHrAlert ? '#ff3366' : '#00f5d4', 40, 160)}
                  </div>
                </div>

                <div className="vital-section">
                  <div className="vital-header">
                    <span className="vital-label">Oxygen Saturation (%)</span>
                    <span className={`vital-value ${isSpo2Alert ? 'danger' : 'normal-spo2'}`}>
                      {latest.spo2}
                    </span>
                  </div>
                  <div className="chart-container">
                    {renderSparkline(spo2History, isSpo2Alert ? '#ff3366' : '#00bbf9', 80, 100)}
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Right Side: Alert History */}
        <div className="history-panel">
          <h3>📋 Alert History</h3>
          <div className="history-scroll">
            {data.alert_history.length === 0 ? (
              <p style={{ color: '#8da4b7' }}>No alerts recorded yet.</p>
            ) : (
              <table style={{ width: '100%', textAlign: 'left', borderCollapse: 'collapse', color: '#fff' }}>
                <thead>
                  <tr style={{ color: '#8da4b7', fontSize: '0.85rem' }}>
                    <th style={{ padding: '8px' }}>Time</th>
                    <th style={{ padding: '8px' }}>Bed</th>
                    <th style={{ padding: '8px' }}>Type</th>
                    <th style={{ padding: '8px' }}>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {data.alert_history.map((alert) => (
                    <tr key={alert.id} style={{ borderTop: '1px solid #2a3b5c', fontSize: '0.9rem' }}>
                      <td style={{ padding: '8px' }}>{alert.timestamp}</td>
                      <td style={{ padding: '8px' }}>{alert.device_id}</td>
                      <td style={{ padding: '8px', color: '#ff3366' }}>{alert.type}</td>
                      <td style={{ padding: '8px', color: alert.acknowledged ? '#00f5d4' : '#ff3366' }}>
                        {alert.acknowledged ? `✅ Ack` : (alert.escalated ? '🚨 Escalated' : '⏳ Pending')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      </div>
        {toast && (
          <div style={{
            position: 'fixed', bottom: '20px', left: '50%', transform: 'translateX(-50%)',
            backgroundColor: '#00f5d4', color: '#0b132b', padding: '12px 24px', 
            borderRadius: '8px', fontWeight: 'bold', fontSize: '1rem', zIndex: 1000,
            boxShadow: '0 4px 12px rgba(0,0,0,0.3)'
          }}>
            {toast}
          </div>
        )}
    </div>
  );
}

export default App;