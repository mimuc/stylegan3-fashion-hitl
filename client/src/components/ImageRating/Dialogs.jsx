
import * as React from 'react';
import { useId } from 'react';
import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import { confirmSatisfiedQuesion, confirmSatisfiedButtonCancel, confirmSatisfiedButtonConfirm, navigateToCompletedText, navigateToQuestionsText, skipTitle, skipWarning, buttonSkip, buttonKeepRating } from "../../locales/en";
import { useNavigate } from 'react-router-dom';
import { getCompletedPath } from './utils';

export function ConfirmDialog(props) {
  const textId = useId();
  const { tutorial } = props;
  const { uuid } = props;
  const { currentIteration } = props;
  const navigate = useNavigate();
  const maxIterationTutorial = 2;

  const handleTutorialDone = () => {
    navigate('/study/rating?uuid=' + new URLSearchParams(window.location.search).get('uuid') + '&taskid=1&iteration=0');
  };

  const handleConfirm = () => {
    if (tutorial) {
      handleTutorialDone();
    } else {
      props.confirm();
    }
  };

  return (
    <Dialog open={props.open} aria-labelledby={textId} sx={{ backdropFilter: "blur(5px)" }}>
      <DialogContent id={textId}>
        {!tutorial && (
          <p>{confirmSatisfiedQuesion}</p>
        )}
        {tutorial && (
          <p>TUTORIAL FINISHED! 🥳 You got it  - The first dress follows on the next page! 😊</p>
        )}
      </DialogContent>
      <DialogActions>
        {!tutorial &&
          <Button variant="outlined" onClick={() => props.cancel()}>
            {confirmSatisfiedButtonCancel}
          </Button>
        }
        <Button variant="contained" onClick={handleConfirm}>
          {confirmSatisfiedButtonConfirm}
        </Button>
      </DialogActions>
    </Dialog>
  )
}

export function DoneDialog(props) {
  const textId = useId();
  const navigate = useNavigate();

  const handleStudyDone = () => {
    navigate(getCompletedPath())
  };

  return (
    <Dialog open={props.open} aria-labelledby={textId} sx={{ backdropFilter: "blur(5px)" }}>
      <DialogContent id={textId}>
        {window.location.pathname.startsWith('/study') ? navigateToQuestionsText : navigateToCompletedText}
      </DialogContent>
      <DialogActions>
        <Button variant="contained" onClick={handleStudyDone}>
          Close
        </Button>
      </DialogActions>
    </Dialog>
  )
}

export function ClickIamSatisfiedButtoDialog(props) {
  const textId = useId();

  const handleClose = () => {
    props.cancel();
    if (props.onEnoughTrials) {
      props.onEnoughTrials(true);
    }
  };

  return (
    <Dialog open={props.open} aria-labelledby={textId} sx={{ backdropFilter: "blur(5px)" }}>
      <DialogContent id={textId}>
        <p> Nice, you got it! 😊 Now click the I am satisfied button to finish a dress. Exit this dialog by clicking the close button.</p>
      </DialogContent>
      <DialogActions>
        <Button variant="contained" onClick={handleClose}>
          Close
        </Button>
      </DialogActions>
    </Dialog>
  )
}

export function SkipDialog({ open, cancel, confirm }) {
  const titleId = useId();
  const textId = useId();
  return (
    <Dialog open={open} onClose={cancel} aria-labelledby={titleId} aria-describedby={textId} sx={{ backdropFilter: "blur(5px)" }}>
      <DialogContent>
        <strong id={titleId}>{skipTitle}</strong>
        <p id={textId}>{skipWarning}</p>
      </DialogContent>
      <DialogActions>
        <Button variant="outlined" onClick={confirm}>{buttonSkip}</Button>
        <Button variant="contained" onClick={cancel} autoFocus>{buttonKeepRating}</Button>
      </DialogActions>
    </Dialog>
  )
}
