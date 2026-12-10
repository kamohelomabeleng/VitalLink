import { useState, useEffect, useRef } from 'react';
import './index.css';

function App() {
  const [readings, setReadings] = useState({});
  const audioContextRef = useRef(null);

  // Initialize Audio Context on first user interaction (browsers require this)
  const initAudio = () => {
    if (!audioContextRef.current) {
      audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)();
    }
  };

  // Function to play a quick beep
  const playAlarm = () => {
    if (!audioContextRef.current) return;
    
    const oscillator = audioContextRef.current.createOscillator();
    const gainNode = audioContextRef.current.createGain();
    
    oscillator.type = 'square';
    oscillator.frequency.value = 880; // High pitch beep
    gainNode.gain.setValueAtTime(0.1, audioContextRef.current.currentTime);
    
    oscillator.connect(gainNode);
    gainNode.connect(audioContextRef.current.destination);
    
    oscillator.start();
    oscillator.stop(audioContextRef.current.currentTime + 0.2); // Beep for 0.2 seconds
  };

  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await fetch('http://127.0.0.1:8000/api/dashboard');
        const data = await response.json();
        setReadings(data);

        // Check if any reading is in an alert state, and if so, beep
        const hasAlert = Object.values(data).some(
          (reading) => reading.heart_rate > 120 || reading.spo2 < 90
        );
        
        if (hasAlert) {
          playAlarm();
        }
      } catch (error) {
        console.error("Error fetching data:", error);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 2000);
    return () => clearInterval(interval);
  }, []);

  // Clicking anywhere on the page initializes the audio context
  return (
    <div className="dashboard-container" onClick={initAudio}>
      <div className="header">
        <h1>🏥 VitalLink Dashboard</h1>
        <h2>Ward 3A - Live Monitor</h2>
      </div>

      <div className="beds-grid">
        {Object.values(readings).map((reading) => {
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