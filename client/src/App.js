import React, { useState, useEffect, useRef } from 'react';
import ImageRatingComponent from './components/ImageRating';
import { Overlay } from './components/overlay';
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
    <div>
      <Overlay
        isOpen={isOverlayOpen}
        onClose={() => setIsOverlayOpen(false)}
        timer={timerRef} // Timer an die Overlay-Komponente weitergeben
      />

      <div style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        height: '100vh',
        fontWeight: 'bold',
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
    </div>
  );
}

export default App;