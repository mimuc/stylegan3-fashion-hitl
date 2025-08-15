import React, { useState, useImperativeHandle, forwardRef } from 'react';
import { Button, Typography } from '@mui/material';
import DiscreteSlider from '../DiscreteSlider';
import CheckroomIcon from '@mui/icons-material/Checkroom';
import { ConfirmDialog } from './ConfirmDialog';
import { buttonSubmitFeedback, buttonConfirmSatisfied } from '../../locales/en';

const DEFAULT_SLIDER_VALUE = 50;

const RatingInput = forwardRef(({ setLatestRating, onSubmitRating, onSatisfyChange, textTaskStatement }, ref) => {
  const [sliderValue, setSliderValue] = useState(DEFAULT_SLIDER_VALUE);
  const [satisfyDialog, setSatisfyDialog] = useState(false);
  const [hasChanged, setHasChanged] = useState(false); // track if slider was moved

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

      <div style={{ width: '100%' }}>
        <DiscreteSlider
          value={sliderValue}
          onChange={handleSliderChange}
        />
      </div>

      <div style={{ display: 'flex', justifyContent: 'center', gap: '10px', marginTop: '10px' }}>
        <Button
          style={{ backgroundColor: '#757578ff', color: 'white' }}
          onClick={onSubmitRating}
          variant="contained"
          disabled={!hasChanged} // disable until moved
        >
          {buttonSubmitFeedback}
        </Button>
        <Button
          style={{ backgroundColor: '#ffffff', color: 'black' }}
          onClick={() => setSatisfyDialog(true)}
          variant="contained"
          startIcon={<CheckroomIcon />}
        >
          {buttonConfirmSatisfied}
        </Button>
      </div>

      <ConfirmDialog
        open={satisfyDialog}
        cancel={() => setSatisfyDialog(false)}
        confirm={() => {
          setSatisfyDialog(false);
          onSatisfyChange(true);
        }}
      />
    </div>
  );
});

export default RatingInput;