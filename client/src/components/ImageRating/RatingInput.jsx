import React, { useState, useImperativeHandle, forwardRef } from 'react';
import { Button, Typography } from '@mui/material';
import DiscreteSlider from '../DiscreteSlider';
import CheckroomIcon from '@mui/icons-material/Checkroom';
import { ConfirmDialog, DoneDialog } from './Dialogs';
import { buttonSubmitFeedback, buttonConfirmSatisfied } from '../../locales/en';

const DEFAULT_SLIDER_VALUE = 50;

const RatingInput = forwardRef(({ setLatestRating, onSubmitRating, onSatisfyChange, textTaskStatement, tutorial, free, isTransition, textSaved }, ref) => {

  const [sliderValue, setSliderValue] = useState(DEFAULT_SLIDER_VALUE);
  const [satisfyDialog, setSatisfyDialog] = useState(false);
  const [hasChanged, setHasChanged] = useState(false); // track if slider was moved
  const [yourDoneDialog, setYourDoneDialog] = useState(false);

  // Expose function to parent
  useImperativeHandle(ref, () => ({
    resetSliderPositionToDefault() {
      setSliderValue(DEFAULT_SLIDER_VALUE);
      setLatestRating(DEFAULT_SLIDER_VALUE);
      setHasChanged(false); // disable button again
    }
  }));

  const handleSliderChange = (value) => {
    setSliderValue(value);
    setLatestRating(value);
    setHasChanged(true); // enable button when moved
  };


  return (
    <div className='ratingInputContainer'>
      <Typography variant="body1" sx={{ mb: 2 }}>
        {textTaskStatement}
      </Typography>
      {/* Add speechbubble for tutorial mode */}
      {tutorial &&
        <div className="speech-bubble speech-bubble-down">
          <p> Please add your ratings here.</p>
        </div>
      }
      <div style={{ width: '100%' }}>
        <DiscreteSlider
          value={sliderValue}
          onChange={handleSliderChange}
          disabled={tutorial}
        />
      </div>

      <div style={{ display: 'flex', justifyContent: 'center', gap: '10px', marginTop: '10px' }}>
        <Button
          style={{ backgroundColor: !hasChanged || isTransition || (free && !textSaved) ? '#757578ff' : '#33a08fff', color: 'white' }}
          onClick={onSubmitRating}
          variant="contained"
          disabled={tutorial || !hasChanged || isTransition || (free && !textSaved)} // disable until moved and text saved in free mode

        >
          {buttonSubmitFeedback}
        </Button>
        <Button
          style={{ backgroundColor: '#ffffff', color: 'black' }}
          onClick={() => setSatisfyDialog(true)}
          variant="contained"
          startIcon={<CheckroomIcon />}
          disabled={tutorial || (free && !textSaved)} // disable until moved
        >
          {buttonConfirmSatisfied}
        </Button>
      </div>
      {/* Add speechbubbles for tutorial mode */}
      <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '10px', gap: '20px' }}>
        {tutorial &&
          <div className="speech-bubble speech-bubble-up-right">
            <p>Confirm your rating to iterate your design.</p>
          </div>
        }
        {tutorial &&
          <div className="speech-bubble speech-bubble-up-left">
            <p>Submit if you are happy with the similarity to the target dress.</p>
          </div>
        }
      </div>


      <ConfirmDialog
        open={satisfyDialog}
        cancel={() => setSatisfyDialog(false)}
        confirm={() => {
          setSatisfyDialog(false);
          if (free) {
            setYourDoneDialog(true);
          } else {
            onSatisfyChange(true);
          }
        }}
        disabled={tutorial}
      />
      <DoneDialog
        open={yourDoneDialog}
        cancel={() => setYourDoneDialog(false)}
        confirm={() => {
          setYourDoneDialog(false);
        }}
        disabled={tutorial}
      />
    </div>
  );
});

export default RatingInput;