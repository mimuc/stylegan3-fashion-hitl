import React, { useEffect, useState } from "react";
import { getInitialImageForTaskId } from "./utils";
import { Box, CircularProgress, Typography } from "@mui/material";
import {textTargetDress} from "../../locales/en";

const ImageDisplayTarget = ({uuid, taskId, tutorial}) => {
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState(false);
  const [src, setSrc] = useState("");

  // Update src and reset state when taskId changes

  useEffect(() => {
    if (uuid && taskId > -1) {
      let newSrc;
      
      // For tutorial mode, still use the server path but with tutorial-uuid
      if (tutorial || uuid === "tutorial-uuid") {
        newSrc = getInitialImageForTaskId("tutorial-uuid", taskId);
      } else {
        newSrc = getInitialImageForTaskId(uuid, taskId);
      }

      console.debug("[ImageDisplayTarget] taskId:", taskId);
      console.debug("[ImageDisplayTarget] tutorial mode:", tutorial);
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
  }, [uuid, taskId, tutorial]);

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
