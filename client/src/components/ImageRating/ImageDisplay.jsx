import React, { useState, useEffect } from "react";
import { Box, CircularProgress, Typography } from "@mui/material";
import { textNewDress } from "../../locales/en";

const ImageDisplay = ({ currentImages, currentImageIndex, isTransition, onImageReady, currentIteration, free, tutorial }) => {
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState(false);
  const [src, setSrc] = useState("");

  const MAX_RETRIES = 0;
  const RETRY_DELAY_MS = 0; // wait 1s between retries

  const tryLoadImage = (url, attempt = 1) => {
    console.debug(`[ImageDisplay] Attempt ${attempt} loading:`, url);
    const img = new Image();
    img.src = url + `?cacheBust=${Date.now()}`; // bust cache each try

    img.onload = () => {
      console.debug(`[ImageDisplay] Loaded successfully on attempt ${attempt}`);
      setLoaded(true);
      setError(false);

      // Notify parent that image is ready after rendering
      if (onImageReady) {
        requestAnimationFrame(() => {
          onImageReady();
        });
      }
    };

    img.onerror = () => {
      console.warn(`[ImageDisplay] Failed to load (attempt ${attempt})`);
      if (attempt < MAX_RETRIES) {
        setTimeout(() => tryLoadImage(url, attempt + 1), RETRY_DELAY_MS);
      } else {
        // Sorry for this super dirty fix - I had no other idea anymore but it works
        console.log(`RELOADDDDDD - currentIteration: ${currentIteration}`);
        window.location.reload();

        //console.error(`[ImageDisplay] Giving up after ${MAX_RETRIES} attempts`);
        setError(true);
      }
    };
  };

  useEffect(() => {
    if (isTransition) {
      console.log('[ImageDisplay] Transition started, clearing src');
      setSrc("");
      setLoaded(false);
      setError(false);
      return;
    }

    if (
      currentImages &&
      currentImages.length > 0 &&
      currentImages[currentImageIndex]
    ) {
      const newSrc = currentImages[currentImageIndex];
      console.log('[ImageDisplay] Trying to load:', newSrc);

      // Check if URL contains a valid UUID (not null or undefined)
      if (newSrc.includes('/null/') || newSrc.includes('/undefined/')) {
        console.warn('[ImageDisplay] Invalid UUID in image URL, skipping load:', newSrc);
        setLoaded(false);
        setError(false);
        setSrc("");
        return;
      }

      setLoaded(false);
      setError(false);
      setSrc(newSrc);
      tryLoadImage(newSrc);
    } else {
      console.log('[ImageDisplay] No images to load, currentImages:', currentImages, 'currentImageIndex:', currentImageIndex);
      setLoaded(false);
      setError(false);
      setSrc("");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentImageIndex, currentImages, isTransition]);

  return (
    <Box sx={{
      width: { xs: '90vw', sm: '20rem', md: '28rem', lg: '35rem' },
      maxWidth: '500px',
      fontSize: 'small',
      display: 'flex',
      flexDirection: 'column',
      // alignItems: 'center'
    }}>
      <Box sx={{
        width: '100%',
        display: 'flex',
        alignItems: 'baseline',
        justifyContent: 'space-between',
        mb: { xs: 1, sm: 0.5, md: 0.75, lg: 1 }
      }}>
        <Typography variant="h6" sx={{
          fontSize: { xs: '1rem', sm: '0.9rem', md: '1rem', lg: '1.25rem' },
          textAlign: 'left',
          fontFamily: 'Arial, sans-serif',
          fontWeight: 'bold'
        }}>
          {textNewDress}
        </Typography>
        {!tutorial || !free && (
          <Typography variant="h6" sx={{
            fontSize: { xs: '1rem', sm: '0.9rem', md: '0.9rem', lg: '0.9rem' },
            textAlign: 'right',
            fontFamily: 'Arial, sans-serif',
            fontWeight: 'bold',
            color: 'text.secondary'
          }}>
            Loop: {currentIteration}
          </Typography>
        )}
        
      </Box>

      <Box sx={{
        width: { xs: '90vw', sm: '20rem', md: '28rem', lg: '35rem' },
        height: { xs: '90vw', sm: '20rem', md: '28rem', lg: '35rem' },
        maxWidth: '500px',
        maxHeight: '500px',
        borderRadius: '0.5rem',
        border: '1px solid #eeeeef',
        boxShadow: '0 4px 8px rgba(0, 0, 0, 0.2)',
        backgroundColor: '#ffffff',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center'
      }}>
        {((!loaded && !error) || isTransition) && <CircularProgress />}
        {loaded && !error && !isTransition && (
          <Box
            component="img"
            src={src}
            alt={`Rating Image ${currentImageIndex + 1}`}
            sx={{
              maxHeight: '100%',
              maxWidth: '100%',
              objectFit: 'contain',
              borderRadius: '0.5rem'
            }}
          />
        )}
      </Box>
    </Box>
  );
};

export default ImageDisplay;