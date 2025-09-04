import React, { useEffect, useState } from 'react';
import { Button, Typography, Box } from '@mui/material';
import ImageRatingComponent from './ImageRatingComponent';
import { tutorialText, taskSteps, taskSteps2, taskSteps3 } from '../locales/en';

const Tutorial = ({ uuid, debugging }) => {

  return (
    <div className='main rating-page'>
      <h2>Tutorial</h2>
      <Box style={{ justifyContent: 'center', alignItems: 'center', marginBottom: '1rem' }}>
        <Box sx={{
          width: { xs: '100%', sm: '75%', md: '85%', lg: '90%' },
          margin: '0 auto',
          padding: { xs: '0 10px', sm: '0', md: '0', lg: '0' },
          fontSize: { xs: '14px', sm: '16px', md: '18px', lg: '18px' },
          lineHeight: { xs: 1.4, sm: 1.5, md: 1.6, lg: 1.6 },
          textAlign: 'left',
        }}>
          {/* <Typography style={{ whiteSpace: "pre-line", lineHeight: 1.2 }} variant="body1" component="p" sx={{ mb: 2 }}>
          {tutorialText}
        </Typography> */}
          <Typography style={{ lineHeight: 1.2 }} variant="body1" component="p" sx={{
            mb: { xs: 0.5, sm: 1, md: 1, lg: 1 },
            fontSize: { xs: '0.8rem', sm: '0.85rem', md: '1rem', lg: '1rem' }
          }}>
            {taskSteps2.map((step, index) => (
              <div key={index}>
                {index + 1}. {step}
              </div>
            ))}
          </Typography>
        </Box>
        <Box sx={{ marginTop: { sm: '-30px', lg: '-100px' } }}>
          <ImageRatingComponent uuid={uuid} timer={false} debugging={debugging} tutorial={true} />
        </Box>
      </Box>
    </div>
  );
};

export default Tutorial;
