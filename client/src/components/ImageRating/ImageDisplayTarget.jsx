import React, { useEffect, useState } from "react";
import { getInitialImageForTaskId } from "./utils";
import { Box, CircularProgress, Typography } from "@mui/material";
import {textTargetDress} from "../../locales/en";

const ImageDisplayTarget = ({uuid, taskId}) => {
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState(false);
  const [src, setSrc] = useState("");

  // Update src and reset state when taskId changes
  useEffect(() => {
    if (taskId) {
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
      console.debug("[ImageDisplayTarget] no taskId — resetting state");
      setLoaded(false);
      setError(false);
      setSrc("");
    }
  }, [taskId]);

  return (
    <Box className="targetImageContainer">
      <Typography variant="h6" sx={{ mb: 1 }}>
        {textTargetDress}
      </Typography>

      <Box className="targetImageBox">
        {/* Spinner while loading */}
        {!loaded && !error && <CircularProgress className="targetImage" />}

        {/* Show image once loaded */}
        {loaded && !error && (
          <Box
            className="targetImage"
            component="img"
            src={src}
            alt={`Target Image for Task ${taskId}`}
          />
        )}

        {/* Show error message if loading fails */}
        {error && (
          <Typography color="error" variant="body2">
            Failed to load image.
          </Typography>
        )}
      </Box>
    </Box>
  );
};

export default ImageDisplayTarget;
