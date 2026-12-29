import React, { useState } from 'react';
import { Button } from '@mui/material';
import { SkipDialog } from './Dialogs';
import { buttonSkip } from '../../locales/en';

/** Skips the task, but only after a warning */
const SkipButton = ({ onSkip, disabled }) => {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button className="rating-skip" variant="outlined" onClick={() => setOpen(true)} disabled={disabled}>{buttonSkip}</Button>
      <SkipDialog open={open} cancel={() => setOpen(false)} confirm={() => { setOpen(false); onSkip(); }} />
    </>
  );
};

export default SkipButton;
