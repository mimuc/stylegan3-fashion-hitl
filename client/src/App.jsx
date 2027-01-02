import './App.css';
import './mobile.css';
import { ThemeProvider } from '@mui/material/styles';
import { theme } from './theme';
import React, { useState, useEffect, useRef, lazy, Suspense } from 'react';
import { BrowserRouter as Router, Route, Routes } from 'react-router-dom';
import { FooterProvider, useFooter } from "./components/FooterContext";
import Footer from "./components/Footer";
import ImageRatingComponent from './components/ImageRatingComponent';
import ImageFreeComponent from './components/ImageFreeComponent';
import WelcomeComponent from './components/WelcomeComponent';
import TutorialComponent from './components/TutorialComponent';
import { Alert } from '@mui/material';
import { questionsNotLoaded, studyErrors } from './locales/en';
import { getUUID } from './components/ImageRating/api';
import Questionnaire from './components/Questionnaire/Questionnaire';
import TaskCompleted from './components/TaskCompleted';
import LandingComponent from './components/LandingComponent';

// Timer importieren
import createTimer from './components/ImageRating/Timer';

// Loaded only on /admin, so that visitors do not get its code
const AdminComponent = lazy(() => import('./components/Admin/AdminComponent'));

function App() {
  const hasOwnTitle = ['/', '/admin'].includes(window.location.pathname.replace(/(.)\/$/, '$1'));
  const [data, setData] = useState([{}])
  const [debugging, setDebugging] = useState(false);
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
  const [startError, setStartError] = useState('');
  let hasRequestedUUID = false;

  useEffect(() => {
    // No session needed: the landing page only links to the modes, each mode then starts its own session
    if (hasOwnTitle) return;
    if (hasRequestedUUID) return;
    hasRequestedUUID = true;

    const qp = new URLSearchParams(window.location.search);
    const uuidParam = qp.get("uuid");
    if (uuidParam) {
      setUuid(uuidParam);
      return;
    }
    getUUID()
      .then(data => {
        // Reload the page with the new uuid and the first task of the page. Other parameters stay.
        const currentParams = new URLSearchParams(window.location.search);
        currentParams.set('uuid', data.uuid);
        currentParams.set('taskid', window.location.pathname.startsWith('/free') ? '10' : '1');
        currentParams.set('iteration', currentParams.get('iteration') || '0');

        window.location.href = `${window.location.origin}${window.location.pathname}?${currentParams}`;
      })
      .catch(err => {
        console.error("Error fetching UUID:", err);
        setStartError(studyErrors[err.studyError] || questionsNotLoaded);
      });
  }, []);


  return (
    <ThemeProvider theme={theme}>
      <div className="App">
        {/* The landing page and the admin page have their own title. Links from and to it load the page anew, so this is always up to date. */}
        {!hasOwnTitle && (
          <header className="App-Header">
            <strong>AI-Dress Designer</strong>
          </header>
        )}
        <FooterProvider>
          <Router>
            {/* display: contents, so that the pages are laid out as if <main> was not there */}
            <main style={{ display: 'contents' }}>
            {startError ? <div className="questions"><Alert severity="error">{startError}</Alert></div> : (
            <Routes>
              <Route path="/" element={<LandingComponent />} />
              <Route path="/admin" element={<Suspense fallback={null}><AdminComponent /></Suspense>} />

              {/* Complete user study. Every page first asks for the questionnaires that are still open, so nobody gets around the consent. */}
              <Route path="/study" element={
                <Questionnaire uuid={uuid} when="before">
                <WelcomeComponent uuid={uuid} debugging={debugging} />
              </Questionnaire>
              } />
              <Route path="/study/tutorial" element={
                <Questionnaire uuid={uuid} when="before">
                <TutorialComponent uuid={uuid} debugging={debugging} />
              </Questionnaire>
              } />
              <Route path="/study/rating" element={
                <Questionnaire uuid={uuid} when="before">
                <ImageRatingComponent timer={timerRef} uuid={uuid} debugging={debugging} tutorial={false} />
              </Questionnaire>
              } />
              <Route path="/study/free" element={
                <Questionnaire uuid={uuid} when="before">
                <ImageFreeComponent timer={timerRef} uuid={uuid} debugging={debugging} />
              </Questionnaire>
              } />
              <Route path="/study/completed" element={
                <Questionnaire uuid={uuid} when="after">
                <TaskCompleted uuid={uuid} debugging={debugging} />
              </Questionnaire>
              } />

              {/* One target dress of the study. The server shuffles the targets for each uuid, so task 1 is a random one. */}
              <Route path="/rate" element={
                <ImageRatingComponent timer={timerRef} uuid={uuid} debugging={debugging} tutorial={false} standalone={true} />
              } />
              <Route path="/rate/completed" element={<TaskCompleted uuid={uuid} standalone={true} />} />

              {/* Free exploration with an own description, as the last task of the study */}
              <Route path="/free" element={
                <ImageFreeComponent timer={timerRef} uuid={uuid} debugging={debugging} standalone={true} />
              } />
              <Route path="/free/completed" element={<TaskCompleted uuid={uuid} standalone={true} />} />
            </Routes>
            )}
            </main>
          </Router>
          <Footer debugging={debugging} />
        </FooterProvider>
      </div>
    </ThemeProvider>
  );
}

export default App;