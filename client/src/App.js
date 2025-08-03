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

  return (
    <Router>
      <div>
        {/* <Overlay
          isOpen={isOverlayOpen}
          onClose={() => setIsOverlayOpen(false)}
          timer={timerRef} // Timer an die Overlay-Komponente weitergeben
        /> */}

        {/* <nav style={{
          backgroundColor: '#f8f8f8',
          padding: '1rem',
          display: 'flex',
          justifyContent: 'center',
          borderBottom: '1px solid #eaeaea'
        }}>
          <Link to="/" style={{ margin: '0 1rem', textDecoration: 'none', color: '#333' }}>
            Bewertung
          </Link>
          <Link to="/umap" style={{ margin: '0 1rem', textDecoration: 'none', color: '#333' }}>
            Latent Space
          </Link>
        </nav> */}

        <Routes>
          <Route path="/umap" element={
            <UmapVisualization />
          } />
          <Route path="/" element={
            <div style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              height: '100vh',
              fontWeight: 'bold'
            }}>
              <div style={{ paddingBottom: '0rem', fontFamily: '', paddingTop: '4rem', fontSize: '1rem' }}>
                <h1>Couture Rêvée</h1>
              </div>
              <div style={{
                paddingRight: '2rem', paddingLeft: '2rem',
              }}>
                <ImageRatingComponent timer={timerRef} />
              </div>
            </div>
          } />
        </Routes>
      </div>
    </Router>
  );
}

export default App;