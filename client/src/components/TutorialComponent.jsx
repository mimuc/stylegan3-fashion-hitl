import React, { useState, useEffect, useRef } from 'react';
import { Button } from '@mui/material';
import ImageRatingComponent from './ImageRatingComponent';
import RatingInput from './ImageRating/RatingInput';
import ImageDisplay from './ImageRating/ImageDisplay';

const Welcome = () => {

  const handleTutorialDone = () => {
  };


  return (
    <div className='main'>

      <h2>Tutorial</h2>
      <p>An AI-dress designer will help you to design dresses, like the ones below.  For this, the AI-dress designer will propose a range of dresses.
        Please provide feedback about AI-designed dresses using a slider to tell how good the enhanced dresses is, compared to the original.
        The AI running in the background will improve the enhanced dresses iteratively according to your feedback. You can click the
        "I'm satisfied" button to terminate if you think the new designed dress is similar to the target dress.</p>
      <div id="iterateController">
        <div style={{ display: 'flex', justifyContent: 'center', marginBottom: '15px' }}>
        </div>
          <div className='flex'>
            <ImageRatingComponent uuid="tutorial-uuid" timer={false} debugging={false} tutorial={true} />
        </div>
      </div>
          <div style={{ textAlign: 'center', marginTop: '20px' }}>
            <Button variant="contained" color="white" onClick={handleTutorialDone}>Done</Button>
          </div>
        </div>
  );
};

export default Welcome;
