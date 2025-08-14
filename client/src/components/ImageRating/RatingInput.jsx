import React from 'react';
import { Button } from '@mui/material';
import DiscreteSlider from '../DiscreteSlider';
import CheckroomIcon from '@mui/icons-material/Checkroom';

import { ConfirmDialog } from './ConfirmDialog';


const RatingInput = ({ newRating, setNewRating, onSubmitRating, onCreateNewTask }) => {

  const [satisfy, setSatisfy] = React.useState(false)
  return (
    <div className='ratingInputContainer'>
      <p>The new designed dress is exactly the same as the target dress.</p>
      <div style={{ width: '100%' }}>
        <DiscreteSlider onChange={(value) => setNewRating(value)} value={newRating} />
      </div>

      <div style={{ display: 'flex', justifyContent: 'center', gap: '10px', marginTop: '10px' }}>
        <Button
          style={{ backgroundColor: '#757578ff', color: 'white' }}
          onClick={onSubmitRating}
          variant="contained"
        >
          Confirm Rating
        </Button>
        <Button
          style={{ backgroundColor: '#ffffff', color: 'black' }}
          onClick={() => setSatisfy(true)}
          variant="contained"
          startIcon={<CheckroomIcon />}
        >
          I am Satisfied
        </Button>
      </div>

      <ConfirmDialog
        open={satisfy}
        cancel={() => setSatisfy(false)}
        confirm={() => {
          setSatisfy(false)
          onCreateNewTask()
        }}
      />
    </div>
  );
};

export default RatingInput;