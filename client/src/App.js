import './App.css';
import React, { useState, useEffect, useRef } from 'react';
import { BrowserRouter as Router, Route, Routes } from 'react-router-dom';
import ImageRatingComponent from './components/ImageRating';
import UmapVisualization from './components/Umap';
// Timer importieren
import createTimer from './components/ImageRating/Timer';

function App() {
  const [data, setData] = useState([{}])
  const [isOverlayOpen, setIsOverlayOpen] = useState(true);
  // Timer-Instanz erstellen
  const timerRef = useRef(createTimer()).current;

  useEffect(() => {
    fetch("https://genfashioneeg.medien.ifi.lmu.de/api/members")
      .then(response => response.json())
      .then(data => console.log(data))
      .catch(error => console.error("Error fetching data:", error));
    setData(data);
  }, []);

  const [uuid, setUuid] = useState(null);
  useEffect(() => {
    const fetchUuid = async () => {
      // get UUID from location href 

      const queryParams = new URLSearchParams(window.location.search);
      const uuidParam = queryParams.get("uuid");
      if (uuidParam) {
        setUuid(uuidParam);
        return;
      } else {
        try {
          const response = await fetch('https://genfashioneeg.medien.ifi.lmu.de/api/uuid');
          const data = await response.json();
          setUuid(data.uuid);
          window.location.href = `${window.location.origin}${window.location.pathname}?uuid=${data.uuid}&taskid=1&iteration=0`;
        } catch (error) {
          console.error('Error fetching UUID:', error);
        }
      }
    };

    fetchUuid();
  }, []);

  return (
    <div className="App">
      <div className="App-Header">
        {/* <strong>Human-in-the-Loop Optimizations: Photo Color Enhancement (Listwise)</strong> */}
        <strong>AI-Dress Designer</strong>
      </div>
      <Router>
        <Routes>
          <Route path="/umap" element={
            <UmapVisualization />
          } />
          <Route path="/" element={
            <ImageRatingComponent timer={timerRef} uuid={uuid} />
          } />
        </Routes>
      </Router>
    </div>
  );
}

export default App;