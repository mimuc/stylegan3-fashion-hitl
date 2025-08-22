
import * as React from 'react';
import Button from '@mui/material/Button';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import { confirmSatisfiedQuesion, confirmSatisfiedButtonCancel, confirmSatisfiedButtonConfirm, navigateToCompletedText } from "../../locales/en";
import { useNavigate } from 'react-router-dom';

export function ConfirmDialog(props) {
  const { tutorial } = props;
  const [countClicks, setCountClicks] = React.useState(0);

  const handleConfirm = () => {
    if (tutorial) {
      const newCount = countClicks + 1;
      setCountClicks(newCount);

      if (newCount >= 3) {
        // Nach dem 3. Klick: Dialog offen lassen und "You got it" zeigen
        setTimeout(() => {
          props.confirm();
        }, 3000); // 2 Sekunden warten, dann schließen
      } else {
        // Vor dem 3. Klick: Dialog sofort schließen
        props.confirm();
      }
    } else {
      // Normal mode: sofort schließen
      props.confirm();
    }
  };

  return (
    <Dialog open={props.open} sx={{ backdropFilter: "blur(5px)" }}>
      <DialogContent>
        {confirmSatisfiedQuesion}
        {tutorial && countClicks >= 3 && (
          <p>You got it 🥳, feel free to start the study tasks now. Click Start Study tasks at the top of the Tutorial page!😊</p>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={() => props.cancel()} style={{ fontWeight: "bold", color: "#757578ff" }}>
          {confirmSatisfiedButtonCancel}
        </Button>
        <Button onClick={handleConfirm} style={{ fontWeight: "bold", color: "#33a08fff" }}>
          {confirmSatisfiedButtonConfirm}
        </Button>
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