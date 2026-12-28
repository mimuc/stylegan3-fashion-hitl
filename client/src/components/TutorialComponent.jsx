import React, { useEffect, useState } from 'react';
import { Button, Typography, Box } from '@mui/material';
import ImageRatingComponent from './ImageRatingComponent';
import { taskSteps2 } from '../locales/en';

const Tutorial = ({ uuid, debugging }) => {

  return (
    <div className='main rating-page'>
      <h1 style={{ fontSize: '1.5em', margin: '0.83em 0' }}>Tutorial</h1>
      <Box sx={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        marginBottom: '1rem'
      }}>
        <Box sx={{
          width: {
            xs: '90%', sm: '80%', md: '50%', lg: '70%'
          },
          fontSize: { xs: '14px', sm: '16px', md: '18px', lg: '18px' },
          lineHeight: { xs: 1.4, sm: 1.5, md: 1.6, lg: 1.6 },
          marginBottom: '2rem'
        }}>
          <Typography
            variant="body1"
            component="ol"
            sx={{
              fontSize: { xs: '0.7rem', sm: '0.8rem', md: '0.85rem', lg: '0.95rem' },
              lineHeight: 1.1,
              textAlign: 'left',
              paddingBottom: '3%',
              paddingLeft: '1rem',
              margin: 0,
              listStylePosition: 'inside',
              '& li::marker': { fontWeight: 'bold' }
            }}
          >
            {taskSteps2.map((step, index) => (
              <li key={index} style={{ paddingLeft: '2.5rem' }}>{step}</li>
            ))}
          </Typography>
        </Box>
        <Box sx={{ marginTop: { sm: '-6rem', lg: '-100px' } }}>
          <ImageRatingComponent uuid={uuid} timer={false} debugging={debugging} tutorial={true} />
        </Box>
      </Box>
    </div>
  );
};

export default Tutorial;