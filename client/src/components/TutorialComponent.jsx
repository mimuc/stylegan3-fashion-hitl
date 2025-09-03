import React, { useEffect, useState } from 'react';
import { Button, Typography, Box } from '@mui/material';
import ImageRatingComponent from './ImageRatingComponent';
import { tutorialText, taskSteps } from '../locales/en';

const Tutorial = ({ uuid, debugging }) => {

  return (
    <div className='main rating-page'>
      <h2>Tutorial</h2>
      <Box sx={{
        width: { xs: '100%', sm: '68%', md: '77%', lg: '83%' },
        maxWidth: { xs: '100%', sm: '700px', md: '800px', lg: '83%' },
        margin: '0 auto',
        padding: { xs: '0 10px', sm: '0', md: '0', lg: '0' },
        fontSize: { xs: '14px', sm: '16px', md: '18px', lg: '18px' },
        lineHeight: { xs: 1.4, sm: 1.5, md: 1.6, lg: 1.6 },
        textAlign: 'justify',
      }}>
        {/* <Typography style={{ whiteSpace: "pre-line", lineHeight: 1.2 }} variant="body1" component="p" sx={{ mb: 2 }}>
          {tutorialText}
        </Typography> */}
        <Typography style={{ lineHeight: 1.2 }} variant="body1" component="p" sx={{ mb: 2 }}>
          {taskSteps.map((step, index) => (
            <div key={index}>
              {index + 1}. {step}
            </div>
          ))}
        </Typography>
      </Box>
      <Box sx={{ marginTop: { sm: '-50px', lg: '-100px' } }}>
        <ImageRatingComponent uuid={uuid} timer={false} debugging={debugging} tutorial={true} />
      </Box>
    </div>
  );
};

export default Tutorial;
