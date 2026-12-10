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
  const [history, setHistory] = useState({});
  const audioContextRef = useRef(null);

  const initAudio = () => {
    if (!audioContextRef.current) {
      audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)();
    }
  };

  const playAlarm = () => {
    if (!audioContextRef.current) return;
    const osc = audioContextRef.current.createOscillator();
    const gain = audioContextRef.current.createGain();
    osc.type = 'square';
    osc.frequency.value = 880;
    gain.gain.setValueAtTime(0.05, audioContextRef.current.currentTime);
    osc.connect(gain);
    gain.connect(audioContextRef.current.destination);
    osc.start();
    osc.stop(audioContextRef.current.currentTime + 0.15);
  };

  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await fetch('http://127.0.0.1:8000/api/dashboard');
        const data = await response.json();
        setHistory(data);

        const hasAlert = Object.values(data).some(
          (patientHistory) => {
            const latest = patientHistory[patientHistory.length - 1];
            return latest && (latest.heart_rate > 120 || latest.spo2 < 90);
          }
        );
        if (hasAlert) playAlarm();
      } catch (error) {
        console.error("Error fetching data:", error);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 2000);
    return () => clearInterval(interval);
  }, []);

  const renderSparkline = (dataPoints, color, min, max) => {
    const chartData = {
      labels: dataPoints.map((_, i) => i),
      datasets: [{
        data: dataPoints,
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

      <div className="beds-grid">
        {Object.entries(history).map(([patientId, readings]) => {
          if (readings.length === 0) return null;
          const latest = readings[readings.length - 1];
          
          const isHrAlert = latest.heart_rate > 120;
          const isSpo2Alert = latest.spo2 < 90;
          const isAlert = isHrAlert || isSpo2Alert;

          const hrHistory = readings.map(r => r.heart_rate);
          const spo2History = readings.map(r => r.spo2);

          return (
            <div key={patientId} className={`bed-card ${isAlert ? 'alert' : ''}`}>
              <h3>
                {latest.device_id}
                <span className="patient-id">{patientId}</span>
              </h3>
              
              {/* Heart Rate Section */}
              <div className="vital-section">
                <div className="vital-header">
                  <span className="vital-label">Heart Rate (BPM)</span>
                  <span className={`vital-value ${isHrAlert ? 'danger' : 'normal-hr'}`}>
                    {latest.heart_rate}
                  </span>
                </div>
                <div className="chart-container">
                  {renderSparkline(
                    hrHistory, 
                    isHrAlert ? '#ff3366' : '#00f5d4', 
                    40, 160
                  )}
                </div>
              </div>

              {/* SpO2 Section */}
              <div className="vital-section">
                <div className="vital-header">
                  <span className="vital-label">Oxygen Saturation (%)</span>
                  <span className={`vital-value ${isSpo2Alert ? 'danger' : 'normal-spo2'}`}>
                    {latest.spo2}
                  </span>
                </div>
                <div className="chart-container">
                  {renderSparkline(
                    spo2History, 
                    isSpo2Alert ? '#ff3366' : '#00bbf9', 
                    80, 100
                  )}
                </div>
              </div>

            </div>
          );
        })}
      </div>
    </div>
  );
}

export default App;