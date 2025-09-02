
import * as React from 'react';
import { useState } from 'react';
import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import { confirmSatisfiedQuesion, confirmSatisfiedButtonCancel, confirmSatisfiedButtonConfirm, navigateToCompletedText } from "../../locales/en";
import { useNavigate } from 'react-router-dom';

export function ConfirmDialog(props) {
  const { tutorial } = props;
  const { uuid } = props;
  const { currentIteration } = props;
  const navigate = useNavigate();
  const maxIterationTutorial = 2;

  const handleTutorialDone = () => {
    navigate('/rating?uuid=' + new URLSearchParams(window.location.search).get('uuid') + '&taskid=1&iteration=0');
  };

  const handleConfirm = () => {
    if (tutorial) {
      handleTutorialDone();
    } else {
      props.confirm();
    }
  };

  return (
    <Dialog open={props.open} sx={{ backdropFilter: "blur(5px)" }}>
      <DialogContent>
        {!tutorial && (
          <p>{confirmSatisfiedQuesion}</p>
        )}
        {tutorial && (
          <p>TUTORIAL FINISHED! 🥳 You got it  - The study tasks will follow on the next page! 😊</p>
        )}
      </DialogContent>
      <DialogActions>
        {!tutorial &&
          <Button onClick={() => props.cancel()} style={{ fontWeight: "bold", color: "#757578ff" }}>
            {confirmSatisfiedButtonCancel}
          </Button>
        }
        <Button onClick={handleConfirm} style={{ fontWeight: "bold", color: "#3a08fff" }}>
          {confirmSatisfiedButtonConfirm}
        </Button>
      </DialogActions>
    </Dialog>
  )
}

export function DoneDialog(props) {
  const { uuid, taskid, iteration } = props;
  const navigate = useNavigate();

  const handleStudyDone = () => {
    navigate(`/completed?uuid=${uuid}&taskid=${taskid}&iteration=${iteration}`)
  };

  return (
    <Dialog open={props.open} sx={{ backdropFilter: "blur(5px)" }}>
      <DialogContent>
        {navigateToCompletedText}
      </DialogContent>
      <DialogActions>
        <Button onClick={handleStudyDone} style={{ fontWeight: "bold" }}>
          Close
        </Button>
      </DialogActions>
    </Dialog>
  )
}

export function ClickIamSatisfiedButtoDialog(props) {

  const handleClose = () => {
    props.cancel();
    if (props.onEnoughTrials) {
      props.onEnoughTrials(true);
    }
  };

  return (
    <Dialog open={props.open} sx={{ backdropFilter: "blur(5px)" }}>
      <DialogContent>
        <p> Nice, you got it! 😊 Now click the I am satisfied button to finish a task. Exit this dialog by clicking the close button.</p>
      </DialogContent>
      <DialogActions>
        <Button onClick={handleClose} style={{ fontWeight: "bold" }}>
          Close
        </Button>
      </DialogActions>
    </Dialog>
  )
}

