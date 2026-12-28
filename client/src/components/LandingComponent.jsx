import React, { useState, useEffect } from 'react';
import { Box, Button, CircularProgress, Typography } from '@mui/material';
import { landingTitle, landingText, landingOptions, buttonStartText, generatorStatusText } from '../locales/en';
import { getStartPath } from './ImageRating/utils';
import { getGeneratorStatus } from './ImageRating/api';

const CHECK_INTERVAL_MS = 2000;

const Landing = () => {
  const [status, setStatus] = useState("checking");
  const ready = status === "success";

  // Ask until the image generator is ready
  useEffect(() => {
    let timeoutId;
    let active = true;
    const check = async () => {
      const newStatus = await getGeneratorStatus();
      if (!active) return;
      setStatus(newStatus);
      if (newStatus !== "success") timeoutId = setTimeout(check, CHECK_INTERVAL_MS);
    };
    check();
    return () => {
      active = false;
      clearTimeout(timeoutId);
    };
  }, []);

  return (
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

    {!ready && (
      <Box role="status" sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '12px', marginBottom: '2.5rem' }}>
        <CircularProgress size={20} aria-hidden="true" />
        <Typography variant="body1" sx={{ fontWeight: 'bold' }}>{generatorStatusText[status] || generatorStatusText.error}</Typography>
      </Box>
    )}

    <Box sx={{ display: 'flex', flexDirection: { xs: 'column', sm: 'row' }, gap: '20px' }}>
      {landingOptions.map(({ path, title, text }) => (
        <Box key={path} component="section" sx={{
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
          <Button variant="contained" color="white" disabled={!ready} href={ready ? getStartPath(path) : undefined}>{buttonStartText}</Button>
        </Box>
      ))}
    </Box>
  </Box>
  );
};

export default Landing;
