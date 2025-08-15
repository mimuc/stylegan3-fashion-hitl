import React from 'react';
import { Button, Typography } from '@mui/material';
import DiscreteSlider from '../DiscreteSlider';
import CheckroomIcon from '@mui/icons-material/Checkroom';

import { ConfirmDialog } from './ConfirmDialog';

import {buttonSubmitFeedback, buttonConfirmSatisfied} from '../../locales/en';


const RatingInput = ({ setNewRating, onSubmitRating, onSatisfyChange, textTaskStatement }) => {

  const [satisfyDialog, setSatisfyDialog] = React.useState(false);
  return (
    <div className='ratingInputContainer'>
      <Typography variant="body1" component="p" sx={{ mb: 2 }}>
        {textTaskStatement}
      </Typography>

      <div style={{ width: '100%' }}>
        <DiscreteSlider onChange={(value) => setNewRating(value)} value="50" />
      </div>

      <div style={{ display: 'flex', justifyContent: 'center', gap: '10px', marginTop: '10px' }}>
        <Button
          style={{ backgroundColor: '#757578ff', color: 'white' }}
          onClick={onSubmitRating}
          variant="contained"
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
};

export default RatingInput;