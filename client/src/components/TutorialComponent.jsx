import React, { useEffect } from 'react';
import { Button, Typography, Box } from '@mui/material';
import ImageRatingComponent from './ImageRatingComponent';
import { tutorialText } from '../locales/en';

const Tutorial = () => {

  useEffect(() => {
    // Ensure tutorial always starts at iteration 0
    const currentUrl = new URL(window.location);
    const urlParams = currentUrl.searchParams;
    
    // Force tutorial to start at iteration 0
    urlParams.set('taskid', '0');
    urlParams.set('iteration', '0');
    
    // Update URL without triggering a page reload
    const newUrl = `${currentUrl.pathname}?${urlParams.toString()}`;
    window.history.replaceState(null, '', newUrl);
  }, []);

  return (
    <div className='main rating-page'>
      <h3 >Tutorial</h3>
      <Box sx={{
        width: { xs: '100%', sm: '68%', md: '77%', lg: '83%' },
        maxWidth: { xs: '100%', sm: '700px', md: '800px', lg: '83%' },
        margin: '0 auto',
        padding: { xs: '0 10px', sm: '0', md: '0', lg: '0' },
        fontSize: { xs: '14px', sm: '16px', md: '18px', lg: '18px' },
        lineHeight: { xs: 1.4, sm: 1.5, md: 1.6, lg: 1.6 },
        textAlign: 'justify',
      }}>
        <Typography style={{ whiteSpace: "pre-line", lineHeight: 1.2 }} variant="body1" component="p" sx={{ mb: 2 }}>
          {tutorialText}
        </Typography>
      </Box>
      <Box sx={{ marginTop: {sm:'-50px', lg:'-100px'} }}>
        <ImageRatingComponent uuid="tutorial-uuid" timer={false} debugging={false} tutorial={true} />
      </Box>
    </div>
  );
};

export default Tutorial;
