import React, { useState, useEffect, useRef } from 'react';
import { Button } from '@mui/material';

const Welcome = ({ debugging }) => {
  const [message, setMessage] = useState("Welcome to the AI-Dress Designer!");
  const messageRef = useRef();

  useEffect(() => {
    messageRef.current = message;
  }, [message]);

  const handleStart = () => {
  };

  const handleDebugTutorial = () => {
    window.location.href = '/tutorial?uuid=' + new URLSearchParams(window.location.search).get('uuid');
  };

  const handleDebugRating = () => {
    window.location.href = '/rating?uuid=' + new URLSearchParams(window.location.search).get('uuid');
  };

  return (
    <div className='main'>
        <h1>{messageRef.current}</h1>
        <Button variant="contained" color="white" onClick={handleStart}>Start</Button>

        {debugging && <div style={{ marginTop: '10rem' }}>
          <p>Debugging is enabled</p>
          <Button variant="contained" color="white" onClick={handleDebugTutorial}>Disable Tutorial</Button><br/>
          <Button variant="contained" color="white" onClick={handleDebugRating}>Debug Rating</Button>
        </div>}
    </div>
  );
};

export default Welcome;
