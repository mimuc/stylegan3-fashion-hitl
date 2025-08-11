import React, { useState, useEffect, useRef } from 'react';
import { BrowserRouter as Router, Route, Routes, Link } from 'react-router-dom';
import ImageRatingComponent from './components/ImageRating';
import { Overlay } from './components/overlay';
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
      try {
        const response = await fetch('https://genfashioneeg.medien.ifi.lmu.de/api/uuid');
        const data = await response.json();
        setUuid(data.uuid);
      } catch (error) {
        console.error('Error fetching UUID:', error);
      }
    };

    fetchUuid();
  }, []);

  return (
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
  );
}

export default App;