import React from 'react';
import { Button } from '@mui/material';
import DiscreteSlider from '../discreteslider';
import CheckroomIcon from '@mui/icons-material/Checkroom';

import { ConfirmDialog } from './ConfirmDialog';


const RatingInput = ({ newRating, setNewRating, onSubmitRating, onCreateNewTask }) => {

  const [satisfy, setSatisfy] = React.useState(false)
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

        <Button
            // onClick={onCreateNewTask}
            onClick={() => setSatisfy(true)}
            variant="contained"
            color="white"
            startIcon={<CheckroomIcon />}
            size="small"
        >I am Satisfied</Button>
      </div>

      <ConfirmDialog
        open={satisfy}
        cancel={() => setSatisfy(false)}
        confirm={() => {
          setSatisfy(false)
          onCreateNewTask()
        }}
      />
    </>
  );
};

export default RatingInput;