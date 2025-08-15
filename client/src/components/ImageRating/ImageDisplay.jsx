import React, { useState, useEffect } from "react";
import { Box, CircularProgress, Typography } from "@mui/material";
import {textNewDress} from "../../locales/en";

const ImageDisplay = ({ currentImages, currentImageIndex }) => {
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState(false);
  const [src, setSrc] = useState("");

  // Load new image whenever index or list changes
  useEffect(() => {
    if (
      currentImages &&
      currentImages.length > 0 &&
      currentImages[currentImageIndex]
    ) {

      const newSrc = currentImages[currentImageIndex];

      console.debug("[ImageDisplay] generated src:", newSrc);

      setLoaded(false);
      setError(false);
      setSrc(newSrc);

      // Preload to trigger load/error
      const img = new Image();
      img.src = newSrc;
      img.onload = () => setLoaded(true);
      img.onerror = () => setError(true);
    } else {
      setLoaded(false);
      setError(false);
      setSrc("");
    }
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
            Failed to load image.
          </Typography>
        )}
      </Box>
    </Box>
  );
};

export default ImageDisplay;
