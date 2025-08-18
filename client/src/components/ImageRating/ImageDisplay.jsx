import React, { useState, useEffect } from "react";
import { Box, CircularProgress, Typography } from "@mui/material";
import { textNewDress } from "../../locales/en";

const ImageDisplay = ({ currentImages, currentImageIndex }) => {
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState(false);
  const [src, setSrc] = useState("");

  const MAX_RETRIES = 5;
  const RETRY_DELAY_MS = 1500; // wait 1.5s between retries

  const tryLoadImage = (url, attempt = 1) => {
    console.debug(`[ImageDisplay] Attempt ${attempt} loading:`, url);
    const img = new Image();
    img.src = url + `?cacheBust=${Date.now()}`; // bust cache each try

    img.onload = () => {
      console.debug(`[ImageDisplay] Loaded successfully on attempt ${attempt}`);
      setLoaded(true);
      setError(false);
    };

    img.onerror = () => {
      console.warn(`[ImageDisplay] Failed to load (attempt ${attempt})`);
      if (attempt < MAX_RETRIES) {
        setTimeout(() => tryLoadImage(url, attempt + 1), RETRY_DELAY_MS);
      } else {
        console.error("[ImageDisplay] Giving up after 3 attempts");
        setError(true);
      }
    };
  };

  useEffect(() => {
    if (
      currentImages &&
      currentImages.length > 0 &&
      currentImages[currentImageIndex]
    ) {
      const newSrc = currentImages[currentImageIndex];
      setLoaded(false);
      setError(false);
      setSrc(newSrc);
      tryLoadImage(newSrc);
    } else {
      setLoaded(false);
      setError(false);
      setSrc("");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentImageIndex, currentImages]);

  return (
    <Box className="ratingImageContainer">
      <Typography variant="h6" sx={{ mb: 1 }}>
        {textNewDress}
      </Typography>

      <Box className="ratingImageBox">
        {!loaded && !error && <CircularProgress />}
        {loaded && !error && (
          <Box
            className="ratingImage"
            component="img"
            src={src}
            alt={`Rating Image ${currentImageIndex + 1}`}
          />
        )}
        {error && (
          <Typography color="error" variant="body2">
            Failed to load image after {MAX_RETRIES} attempts.
          </Typography>
        )}
      </Box>
    </Box>
  );
};

export default ImageDisplay;