import './App.css';
import React, { useState, useEffect, useRef } from 'react';
import { BrowserRouter as Router, Route, Routes } from 'react-router-dom';
import { FooterProvider } from "./components/FooterContext";
import Footer from "./components/Footer";
import ImageRatingComponent from './components/ImageRatingComponent';
import WelcomeComponent from './components/WelcomeComponent';
import TutorialComponent from './components/TutorialComponent';

// Timer importieren
import createTimer from './components/ImageRating/Timer';

function App() {
  const [data, setData] = useState([{}])
  const [isOverlayOpen, setIsOverlayOpen] = useState(true);
  const [debugging, setDebugging] = useState(true);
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
        <strong>AI-Dress Designer: Couture Revée</strong>
      </div>
      <FooterProvider>
        <Router>
          <Routes>
            <Route path="/" element={
              <WelcomeComponent  uuid={uuid} debugging={debugging}/>
            } />
            <Route path="/tutorial" element={
              <TutorialComponent uuid={uuid} debugging={debugging}/>
            } />
            <Route path="/rating" element={
              <ImageRatingComponent timer={timerRef} uuid={uuid}  debugging={debugging} />
            } />
          </Routes>
        </Router>
        <Footer />
    </FooterProvider>
    </div>
  );
}

export default App;