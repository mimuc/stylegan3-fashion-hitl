import React, { useState, useImperativeHandle, forwardRef, useEffect } from 'react';
import { Button, Typography, Box } from '@mui/material';
import DiscreteSlider from '../DiscreteSlider';
import CheckroomIcon from '@mui/icons-material/Checkroom';
import { ConfirmDialog, DoneDialog, ClickIamSatisfiedDialog } from './Dialogs';
import { buttonSubmitFeedback, buttonConfirmSatisfied } from '../../locales/en';

const DEFAULT_SLIDER_VALUE = 50;

const RatingInput = forwardRef(({ uuid, setLatestRating, onSubmitRating, onSatisfyChange, textTaskStatement, tutorial, free, isTransition, textSaved, currentIteration }, ref) => {

  console.log('RatingInput received uuid:', uuid); // Debug log
  console.log('RatingInput currentIteration:', currentIteration); // Debug log

  // Get URL parameters
  const urlParams = new URLSearchParams(window.location.search);
  const taskid = urlParams.get('taskid') || '0';
  const iteration = urlParams.get('iteration') || '0';

  const [sliderValue, setSliderValue] = useState(DEFAULT_SLIDER_VALUE);
  const [satisfyDialog, setSatisfyDialog] = useState(false);
  const [hasChanged, setHasChanged] = useState(false); // track if slider was moved
  const [yourDoneDialog, setYourDoneDialog] = useState(false);
  const [hasSubmitted, setHasSubmitted] = useState(true);
  const [isSatisfied, setIsSatisfied] = useState(false);
  const [isAddRatings, setIsAddRatings] = useState(true);
  const [hasProvidedFeedback, setHasProvidedFeedback] = useState(false); // Track if user has provided any feedback
  const [finishTutorialCount, setFinishTutorialCount] = useState(0);
  const [clickIamSatisfiedDialog, setClickIamSatisfiedDialog] = useState(false);
  const [tutorialCompleted, setTutorialCompleted] = useState(false);

  const maxTutorialCount = 8;

  useEffect(() => {
    if (!tutorial) {
      setFinishTutorialCount(0);

    }
  }, [tutorial]);

  useEffect(() => {
    if (hasChanged) {
      setIsAddRatings(false);
    }
    else if (hasSubmitted) {
      setIsAddRatings(true);
    }
  }, [hasChanged]);

  useImperativeHandle(ref, () => ({
    resetSliderPositionToDefault() {
      setSliderValue(DEFAULT_SLIDER_VALUE);
      setLatestRating(DEFAULT_SLIDER_VALUE);
      if (!tutorial) {
        setHasChanged(false);

      }
      setHasChanged(false);
      setTimeout(() => {
        if (tutorial) {
          setHasChanged(false);
        }
        //setHasSubmitted(false);
        setIsSatisfied(false);
      }, 350);
    }
  }));

  const handleSliderChange = (value) => {
    setSliderValue(value);
    setLatestRating(value);
    setHasChanged(true);
  };



  return (
    <Box sx={{
      display: 'block',
      marginTop: { xs: '2rem', sm: '2rem', lg: '3rem' },
      textAlign: 'center',
      fontSize: 'small',
      padding: 0,
      width: '100%',
      maxWidth: { xs: '90vw', sm: '20rem', md: '28rem', lg: '35rem' }
    }}>
      <Typography variant="body1" sx={{
        mb: { xs: 1, sm: 1.5, lg: 2 },
        fontSize: { xs: '0.8rem', sm: '0.85rem', md: '0.9rem', lg: '1rem' },
        lineHeight: 1.4,
        textAlign: 'justify'
      }}>
        {textTaskStatement}
      </Typography>
      {tutorial &&
        <div
          className="speech-bubble speech-bubble-down"
          style={{
            borderColor: isAddRatings ? '#33a08fff' : '#ffffff',
            color: hasChanged ? 'white' : 'black',
            '--arrow-color': isAddRatings ? '#33a08fff' : '#ffffff'
          }}
        >
          <p>Add your rating here please.</p>
        </div>
      }
      <Box sx={{ width: '100%' }}>
        <DiscreteSlider
          value={sliderValue}
          onChange={handleSliderChange}
          disabled={isTransition}
        />
      </Box>

      <Box sx={{
        display: 'flex',
        justifyContent: 'center',
        gap: { xs: '8px', sm: '10px' },
        marginTop: '10px',
        flexDirection: { xs: 'column', sm: 'row' },
        alignItems: 'center'
      }}>
        <Button
          style={{ backgroundColor: !hasChanged || isTransition || (free && !textSaved) || (hasChanged && tutorial && tutorialCompleted) ? '#757578ff' : '#33a08fff', color: 'white' }}
          onClick={() => {
            if (tutorial) {
              setHasSubmitted(true);
              setFinishTutorialCount(finishTutorialCount + 1);
              if (finishTutorialCount >= maxTutorialCount - 1) {
                setClickIamSatisfiedDialog(true);
                setTutorialCompleted(true);

              }
              setHasProvidedFeedback(true);
              if (onSubmitRating) {
                onSubmitRating();

              }
            } else {
              // Non-tutorial mode (rating component)
              setHasSubmitted(true);
              setHasProvidedFeedback(true);
              if (onSubmitRating) {
                onSubmitRating();
              }
            }
          }}
          variant="contained"
          disabled={!hasChanged || isTransition || (free && !textSaved) || (hasChanged && tutorial && tutorialCompleted)}
          sx={{
            fontSize: { xs: '0.8rem', sm: '0.875rem' },
            padding: { xs: '8px 16px', sm: '6px 16px' },
            width: { xs: '100%', sm: 'auto' },
            maxWidth: { xs: '250px', sm: 'none' }
          }}
        >
          {buttonSubmitFeedback}
        </Button>
        <Button
          style={{ backgroundColor: '#ffffff', color: 'black' }}
          onClick={() => {
            if (tutorial) {
              setIsSatisfied(true);

            }
            setSatisfyDialog(true);
          }}
          variant="contained"
          startIcon={<CheckroomIcon />}
          disabled={(free && !textSaved) || (isTransition) || (currentIteration === 0)}
          sx={{
            fontSize: { xs: '0.8rem', sm: '0.875rem' },
            padding: { xs: '8px 16px', sm: '6px 16px' },
            width: { xs: '100%', sm: 'auto' },
            maxWidth: { xs: '250px', sm: 'none' }
          }}
        >
          {buttonConfirmSatisfied}
        </Button>
      </Box>

      {/* Speech bubbles for tutorial mode */}
      <Box sx={{
        display: 'flex',
        justifyContent: 'space-between',
        marginTop: '10px',
        gap: '20px',
        flexDirection: { xs: 'column', sm: 'row' }
      }}>
        {tutorial &&
          <div
            className="speech-bubble speech-bubble-up-right"
            style={{
              borderColor: hasChanged ? '#33a08fff' : '#ffffff',
              '--arrow-color': hasChanged ? '#33a08fff' : '#ffffff'
            }}
          >
            <p> Confirm your rating to iterate the dress design.</p>
          </div>
        }
        {tutorial &&
          <div
            className="speech-bubble speech-bubble-up-left"
            style={{
              borderColor: hasSubmitted ? '#f1b018ff' : '#ffffff',
              '--arrow-color': hasSubmitted ? '#f1b018ff' : '#ffffff'
            }}
          >
            <p>Submit if you are happy with the similarity to the target dress.</p>
          </div>
        }
      </Box>

      <ConfirmDialog
        open={satisfyDialog}
        cancel={() => {
          setSatisfyDialog(false);
          if (tutorial) {
            setIsSatisfied(false); // Reset tutorial state if cancelled
          }
        }}
        confirm={() => {
          setSatisfyDialog(false);
          if (free) {
            setYourDoneDialog(true);
          } else {
            onSatisfyChange(true);
          }
        }}
        disabled={false}
        tutorial={tutorial}
        uuid={uuid}
        currentIteration={currentIteration}
      />
      <DoneDialog
        open={yourDoneDialog}
        cancel={() => setYourDoneDialog(false)}
        confirm={() => {
          setYourDoneDialog(false);
        }}
        disabled={false}
        uuid={uuid}
        taskid={taskid}
        iteration={iteration}
      />
      <ClickIamSatisfiedDialog
        open={clickIamSatisfiedDialog}
        cancel={() => {
          setClickIamSatisfiedDialog(false);
          setFinishTutorialCount(0); // Tutorial count zurücksetzen
        }}
        tutorial={tutorial}
        uuid={uuid}
        taskid={taskid}
        iteration={iteration}
      />
    </Box>
  );
});

export default RatingInput;