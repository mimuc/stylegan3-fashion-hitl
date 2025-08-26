import { Button, Typography } from '@mui/material';
import ImageRatingComponent from './ImageRatingComponent';
import { tutorialText } from '../locales/en';

const Tutorial = () => {

  return (
    <div className='main rating-page'>
      <h3 >Tutorial</h3>
      <div className='text-container-tutorial'>
        <Typography style={{ whiteSpace: "pre-line", lineHeight: 1.2 }} variant="body1" component="p" sx={{ mb: 2 }}>
          {tutorialText}
        </Typography>
      </div>
      <div style={{ marginTop: '-50px' }}>
        <ImageRatingComponent uuid="tutorial-uuid" timer={false} debugging={false} tutorial={true} />
      </div>
    </div>
  );
};

export default Tutorial;
