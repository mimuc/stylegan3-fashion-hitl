import * as React from 'react';
import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import { confirmSatisfiedQuesion, confirmSatisfiedButtonCancel, confirmSatisfiedButtonConfirm } from "../../locales/en";
import { pleaseRateImage } from "../../locales/en";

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

