import * as React from 'react';
import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import { confirmSatisfiedQuesion, confirmSatisfiedButtonCancel, confirmSatisfiedButtonConfirm, navigateToCompletedText } from "../../locales/en";
import { useNavigate } from 'react-router-dom';


export function ConfirmDialog(props) {


  return (
    <Dialog open={props.open} sx={{ backdropFilter: "blur(5px)" }}>
      <DialogContent>
        {confirmSatisfiedQuesion}
      </DialogContent>
      <DialogActions>
        <Button onClick={() => props.cancel()} style={{ fontWeight: "bold", color: "#757578ff" }}>{confirmSatisfiedButtonCancel}</Button>
        <Button onClick={() => props.confirm()} style={{ fontWeight: "bold", color: "#33a08fff" }}>{confirmSatisfiedButtonConfirm}</Button>
      </DialogActions>
    </Dialog>
  )
}


export function DoneDialog(props) {
  const navigate = useNavigate();

  const handleStudyDone = () => {
    // DON'T call props.confirm() - just navigate directly
    navigate('/completed');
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