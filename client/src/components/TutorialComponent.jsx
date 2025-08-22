import React, { useState, useEffect, useRef } from 'react';
import { Button, Typography } from '@mui/material';
import ImageRatingComponent from './ImageRatingComponent';
import { useNavigate } from "react-router-dom";
import { tutorialText } from '../locales/en';

const Welcome = () => {
  const navigate = useNavigate();

  const handleTutorialDone = () => {
    navigate(window.location.href = '/rating?uuid=' + new URLSearchParams(window.location.search).get('uuid') + '&taskid=0&iteration=0');
  };

  return (
    <div className='main welcome-page'>
      <h2>Tutorial</h2>
      <div className='text-container'>
        <Typography style={{ whiteSpace: "pre-line", lineHeight: 1.2 }} variant="body1" component="p">
          {tutorialText}
        </Typography>
      </div>
      <div id="iterateController ">
        <Button style={{ backgroundColor: '#ffffff', color: 'black', marginTop: '10px' }} variant='contained'
          onClick={handleTutorialDone}
        >
          Start Study Tasks
        </Button>
        <div style={{ display: 'flex', justifyContent: 'center', marginBottom: '10px' }}>
        </div>
        <div className='flex'>
          <ImageRatingComponent uuid="tutorial-uuid" timer={false} debugging={false} tutorial={true} />
        </div>
      </div>
    </div>
  );
};


export default Welcome;
