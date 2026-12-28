import React, { useEffect, useState } from "react";
import { getInitialImageForTaskId } from "./utils";
import { Box, CircularProgress, Typography } from "@mui/material";
import { textTargetDress } from "../../locales/en";

const ImageDisplayTarget = ({ uuid, taskId }) => {
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState(false);
  const [src, setSrc] = useState("");

  // Update src and reset state when taskId changes

  useEffect(() => {
    if (uuid && taskId > -1) {
      const newSrc = getInitialImageForTaskId(uuid, taskId);

      console.debug("[ImageDisplayTarget] taskId:", taskId);
      console.debug("[ImageDisplayTarget] generated src:", newSrc);

      setLoaded(false);
      setError(false);
      setSrc(newSrc);

      // Preload image to trigger load/error events (even from cache)
      const img = new Image();
      img.src = newSrc;

      img.onload = () => {
        console.debug("[ImageDisplayTarget] onload fired:", newSrc);
        setSrc(newSrc);
        setLoaded(true);
      };

      img.onerror = (ev) => {
        console.error("[ImageDisplayTarget] onerror fired for:", newSrc, ev);
        setError(true);
      };
    } else {
      console.debug(`[ImageDisplayTarget] uuid or taskId missing — resetting state, current values: uuid: ${uuid}, taskId: ${taskId}`);
      setLoaded(false);
      setError(false);
      setSrc("");
    }
  }, [uuid, taskId]);

  return (
    <Box sx={{
      width: { xs: '90vw', sm: '12rem', md: '14rem', lg: '17rem' },
      maxWidth: '400px',
      justifyContent: 'flex-start',
      position: 'relative',
      fontSize: 'small',
      alignItems: 'self-start',
      display: 'flex',
      flexDirection: 'column'
    }}>
      <Typography variant="h6" component="h2" sx={{
        mb: { xs: 1, sm: 0.5, md: 0.75, lg: 1 },
        fontSize: { xs: '1rem', sm: '0.9rem', md: '1rem', lg: '1.25rem' },
        textAlign: 'center',
        fontFamily: 'Arial, sans-serif',
        fontWeight: 'bold'
      }}>
        {textTargetDress}
      </Typography>

      <Box sx={{
        width: { xs: '90vw', sm: '12rem', md: '14rem', lg: '17rem' },
        height: { xs: '90vw', sm: '12rem', md: '14rem', lg: '17rem' },
        maxWidth: '400px',
        maxHeight: '400px',
        borderRadius: '0.5rem',
        border: '1px solid #eeeeef',
        boxShadow: '0 4px 8px rgba(0, 0, 0, 0.2)',
        backgroundColor: '#ffffff',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center'
      }}>
        {/* Spinner while loading */}
        {!loaded && !error && <CircularProgress aria-label="Loading the target dress" />}

        {/* Show image once loaded */}
        {loaded && !error && (
          <Box
            component="img"
            src={src}
            alt={`Target Image for Task ${taskId}`}
            sx={{
              maxHeight: '100%',
              maxWidth: '100%',
              objectFit: 'contain',
              borderRadius: '0.5rem'
            }}
          />
        )}

        {/* Show error message if loading fails */}
        {error && (
          <Typography color="error" variant="body2" sx={{
            fontSize: { xs: '0.8rem', sm: '0.875rem' }
          }}>
            Failed to load image.
          </Typography>
        )}
      </Box>
    </Box>
  );
};

export default ImageDisplayTarget;

