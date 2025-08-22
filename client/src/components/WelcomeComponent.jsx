import React, { useState, useEffect, useRef } from 'react';
import { Button, styled } from '@mui/material';
import { Typography, List, ListItem, ListItemText } from "@mui/material";
import { taskIntro, taskSteps, buttonStartText, welcomeText, welcomeThanks } from "../locales/en";
import { Box } from "@mui/material";
import { useNavigate } from "react-router-dom";
import ImageDisplay from './ImageRating/ImageDisplay';

const Welcome = ({ debugging }) => {
  const [message, setMessage] = useState("Welcome to the AI-Dress Designer!");
  const messageRef = useRef();

  useEffect(() => {
    messageRef.current = message;
  }, [message]);

  const navigate = useNavigate();

  const handleStart = () => {
    handleDebugTutorial();
  };

  const handleDebugTutorial = () => {
    window.location.href = '/tutorial?uuid=' + new URLSearchParams(window.location.search).get('uuid');
  };

  const handleDebugRating = () => {
    window.location.href = '/rating?uuid=' + new URLSearchParams(window.location.search).get('uuid') + '&taskid=0&iteration=0';
  };

  const handleDebugFree = () => {
    window.location.href = '/free?uuid=' + new URLSearchParams(window.location.search).get('uuid') + '&taskid=99&iteration=0';
  };



  return (
    <div className='main welcome-page'>
      <h3>{messageRef.current}</h3>
      <div className='text-container'>
        <Typography style={{ whiteSpace: "pre-line", lineHeight: 1.2 }} variant="body1" component="p" sx={{ mb: 2 }}>
          {welcomeText}
        </Typography>
        <Typography variant="body1" component="p" sx={{ mb: 2 }}>
          {welcomeThanks}
        </Typography>
      </div>

      <div className='rowFlex'>

        <div className='flex-container-welcome'>
          <div className="welcome-imgs">
            <img
              src="/1.png"
              alt="Example 1"
              className="each-welcome-img"
            />
          </div>
          <div className="welcome-imgs">
            <img
              src="/4.png"
              alt="Example 2"
              className="each-welcome-img"
            />
          </div>
        </div>


      </div>
      <Button style={{ marginTop: '40px' }} variant="contained" color="white" onClick={handleStart}>{buttonStartText}</Button>
      {debugging && <Box className="debugBox" sx={{ marginTop: '10rem' }}>
        <Typography variant="body1" component="p" sx={{ mb: 2 }}>
          Debugging Enabled
        </Typography>
        <Button variant="contained" color="white" onClick={handleDebugTutorial}>Debug Tutorial</Button><br />
        <Button variant="contained" color="white" onClick={handleDebugRating}>Debug Rating</Button><br />
        <Button variant="contained" color="white" onClick={handleDebugFree}>Debug Free Exploration</Button>
      </Box>}
    </div>
  );
};

export default Welcome;
