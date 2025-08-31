
import * as React from 'react';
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

  const handleTutorialDone = () => {
    navigate('/rating?uuid=' + new URLSearchParams(window.location.search).get('uuid') + '&taskid=0&iteration=0');
  };

  //window.location.href = '/rating?uuid=' + new URLSearchParams(window.location.search).get('uuid') + '&taskid=0&iteration=0';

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
        {!tutorial &&
          { confirmSatisfiedQuesion }
        }
        {tutorial && (
          <p>TUTORIAL FINISHED! 🥳 You got it  - The study tasks will follow on the next page! 😊</p>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={() => props.cancel()} style={{ fontWeight: "bold", color: "#757578ff" }}>
          {confirmSatisfiedButtonCancel}
        </Button>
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

export function ClickIamSatisfiedDialog(props) {
  const { uuid, taskid, iteration, tutorial } = props;

  const handleConfirm = () => {
    props.cancel(); // Close the dialog
  };

  return (
    <Dialog open={props.open} sx={{ backdropFilter: "blur(5px)" }}>
      <DialogContent>
        <p> Next click the I am satisfied button to finish the example task. Exit this dialog by clicking the cancel button.</p>
      </DialogContent>
      <DialogActions>
        <Button onClick={() => props.cancel()} style={{ fontWeight: "bold", color: "#757578ff" }}>
          {confirmSatisfiedButtonCancel}
        </Button>
      </DialogActions>
    </Dialog>
  )
}