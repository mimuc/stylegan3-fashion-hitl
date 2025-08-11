import React from 'react';
import { Button } from '@mui/material';
import DiscreteSlider from '../discreteslider';

const RatingInput = ({ newRating, setNewRating, onSubmitRating, onNoOpinion }) => {
  return (
    <>
      <div style={{ width: '100%', maxWidth: '400px', margin: '20px 0' }}>
        <DiscreteSlider onChange={(value) => setNewRating(value)} value={newRating} />
      </div>

      <div style={{ display: 'flex', justifyContent: 'center', gap: '10px', marginTop: '10px' }}>
        <Button
          onClick={onSubmitRating}
          variant="contained"
          color='gray'
        >
          Confirm Rating
        </Button>

        {/* <Button
          onClick={onNoOpinion}
          variant="outlined"
          color="black"
        >
          No Opinion
        </Button> */}
      </div>
    </>
  );
};

export default RatingInput;