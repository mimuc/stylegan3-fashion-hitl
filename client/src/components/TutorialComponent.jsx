import React, { useState, useEffect, useRef } from 'react';
import { Button } from '@mui/material';

const Welcome = () => {

  const handleTutorialDone = () => {
  };

  return (
    <div className='main'>
        <h1>Todo: Implement the Tutorial here.</h1>
        <Button variant="contained" color="white" onClick={handleTutorialDone}>Done</Button>
    </div>
  );
};

export default Welcome;
