import React, { useEffect, useState } from 'react';
import { Button, Typography, Box } from '@mui/material';
import ImageRatingComponent from './ImageRatingComponent';
import { tutorialText, taskSteps, taskSteps2, taskSteps3 } from '../locales/en';

const Tutorial = ({ uuid, debugging }) => {

  return (
    <div className='main rating-page'>
      <h2>Tutorial</h2>
      <Box style={{ marginBottom: '1rem' }}>
        <Box sx={{
          width: { xs: '100%', sm: '75%', md: '85%', lg: '90%' },
          fontSize: { xs: '14px', sm: '16px', md: '18px', lg: '18px' },
          lineHeight: { xs: 1.4, sm: 1.5, md: 1.6, lg: 1.6 },
          textAlign: 'left',
        }}>
          <Typography
            variant="body1"
            component="div"
            sx={{
              fontSize: { xs: '0.7rem', sm: '0.75rem', md: '0.85rem', lg: '0.95rem' },
              paddingLeft: '60px',
              lineHeight: 1.1
            }}
          >
            {taskSteps2.map((step, index) => (
              <div key={index} style={{
                marginLeft: '20px',  // Additional margin for each step
                paddingBottom: '3px'
              }}>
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