import React, { useState, useEffect } from 'react';
// Ändere den Import-Pfad von './components/image_ratings' zu './components/ImageRating'
import ImageRatingComponent from './components/ImageRating';
import { Overlay } from './components/overlay';

function App() {

  const [data, setData] = useState([{}])
  const [isOverlayOpen, setIsOverlayOpen] = useState(true);

  useEffect(() => {
    fetch("https://genfashioneeg.medien.ifi.lmu.de/api/members")
      .then(response => response.json())
      .then(data => console.log(data))
      .catch(error => console.error("Error fetching data:", error));
    setData(data);
    console.log(data);

  }, []);

  return (
    <div>
      <Overlay isOpen={isOverlayOpen} onClose={() => setIsOverlayOpen(false)}>

      </Overlay>

      <div style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        height: '100vh',
        fontWeight: 'bold',

      }}>
        <div style={{ paddingBottom: '0rem', fontFamily: '', paddingTop: '4rem', fontSize: '1rem' }}>
          <h1>Couture Rêvée</h1>
          {/* <h2>Geträumte Schneiderei</h2>*/}
        </div>
        <div style={{
          paddingRight: '2rem', paddingLeft: '2rem',
        }}>
          <ImageRatingComponent></ImageRatingComponent>
        </div>

      </div>
    </div>
  );
}

export default App;
