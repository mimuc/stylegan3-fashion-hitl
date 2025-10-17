import * as React from 'react';
import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import { confirmSatisfiedQuesion, confirmSatisfiedButtonCancel, confirmSatisfiedButtonConfirm, YourDone } from "../../locales/en";
import { useNavigate } from 'react-router-dom';


export function ConfirmDialog(props) {


  return (
    <Dialog open={props.open} sx={{ backdropFilter: "blur(5px)" }}>
      <DialogContent>
        {confirmSatisfiedQuesion}
      </DialogContent>
      <DialogActions>
        <Button onClick={() => props.cancel()} style={{ fontWeight: "bold" }}>{confirmSatisfiedButtonCancel}</Button>
        <Button onClick={() => props.confirm()} style={{ fontWeight: "bold" }}>{confirmSatisfiedButtonConfirm}</Button>
      </DialogActions>
    </Dialog>
  )
}


export function DoneDialog(props) {

  const navigate = useNavigate();

  const handleStudyDone = () => {
    navigate('/completed');
  };
  return (
    <Dialog open={props.open} sx={{ backdropFilter: "blur(5px)" }}>
      <DialogContent>
        {YourDone}
      </DialogContent>
      <DialogActions>
        <Button onClick={handleStudyDone}>Close</Button>
      </DialogActions>
    </Dialog>
  )
}