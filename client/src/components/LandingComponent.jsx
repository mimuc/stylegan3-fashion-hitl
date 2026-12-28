import React from 'react';
import { Box, Button, Typography } from '@mui/material';
import { landingTitle, landingText, landingOptions, buttonStartText } from '../locales/en';
import { getStartPath } from './ImageRating/utils';

const Landing = () => (
  <Box sx={{ width: '100%', maxWidth: '960px', margin: '0 auto', padding: '7rem 15px 2rem', textAlign: 'center' }}>
    <Typography variant="h3" component="h1" sx={{
      marginBottom: '1.5rem',
      fontSize: { xs: '1.2rem', sm: '1.5rem', lg: '2.125rem' },
      fontFamily: 'Arial, sans-serif',
      fontWeight: 'bold'
    }}>
      {landingTitle}
    </Typography>
    <Typography variant="body1" sx={{ marginBottom: '2.5rem' }}>{landingText}</Typography>

    <Box sx={{ display: 'flex', flexDirection: { xs: 'column', sm: 'row' }, gap: '20px' }}>
      {landingOptions.map(({ path, title, text }) => (
        <Box key={path} sx={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          padding: '20px',
          border: '1px solid #eeeeef',
          borderRadius: '0.5rem',
          boxShadow: '0 4px 8px rgba(0, 0, 0, 0.2)',
          backgroundColor: 'white'
        }}>
          <Typography variant="h6" component="h2" sx={{ fontFamily: 'Arial, sans-serif', fontWeight: 'bold' }}>{title}</Typography>
          <Typography variant="body2" sx={{ margin: '1rem 0 1.5rem', flexGrow: 1 }}>{text}</Typography>
          {/* href loads the page anew, so that every start gets its own uuid */}
          <Button variant="contained" color="white" href={getStartPath(path)}>{buttonStartText}</Button>
        </Box>
      ))}
    </Box>
  </Box>
);

export default Landing;
