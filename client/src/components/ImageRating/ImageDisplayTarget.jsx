import React, { useEffect, useState } from "react";
import { getInitialImageForTaskId } from "./utils";
import { CircularProgress, Typography } from "@mui/material";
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
    <section>
      <h2>{textTargetDress}</h2>
      <div className="rating-box">
        {!loaded && !error && <CircularProgress color="inherit" aria-label="Loading the target dress" />}
        {loaded && !error && <img src={src} alt="Target dress" />}
        {error && <Typography color="error" variant="body2">Failed to load image.</Typography>}
      </div>
    </section>
  );
};

export default ImageDisplayTarget;
