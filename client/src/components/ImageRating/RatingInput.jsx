import React, { useState, useImperativeHandle, forwardRef, useEffect } from 'react';
import { Button } from '@mui/material';
import DiscreteSlider from '../DiscreteSlider';
import { ConfirmDialog, DoneDialog, ClickIamSatisfiedButtoDialog } from './Dialogs';
import { CONFIG } from '../../config';
import { buttonSubmitFeedback, buttonConfirmSatisfied, textNextDresses, tutorialHintRate, tutorialHintSubmit } from '../../locales/en';

const DEFAULT_SLIDER_VALUE = 50;

const RatingInput = forwardRef(({ uuid, setLatestRating, onSubmitRating, onSatisfyChange, textTaskStatement, tutorial, free, isTransition, textSaved, currentIteration, currentImageIndex, skip }, ref) => {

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
  const [clickIamSatisfiedDialog, setClickIamSatisfiedDialog] = useState(false);
  const [isEnoughTrials, setIsEnoughTrials] = useState(false); // Track if enough trials in tutorial


  useEffect(() => {
    if (tutorial && currentIteration >= 2 && !isEnoughTrials) {
      setClickIamSatisfiedDialog(true);
    }
  }, [tutorial, currentIteration, isEnoughTrials]);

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
      }, 350);
    }
  }));

  const handleSliderChange = (value) => {
    setSliderValue(value);
    setLatestRating(value);
    setHasChanged(true);
  };



  return (
    <div className="rating-panel">
      {tutorial && <p className="rating-hint" role="status">{hasChanged ? tutorialHintSubmit : tutorialHintRate}</p>}
      <div className="rating-progress">
        <div aria-hidden="true">
          {Array.from({ length: CONFIG.IMAGES_PER_ITERATION }, (_, i) => (
            <i key={i} className={isTransition || i < currentImageIndex ? 'done' : i === currentImageIndex ? 'now' : undefined} />
          ))}
        </div>
        <span role="status">
          {isTransition ? textNextDresses : `Rating ${currentImageIndex + 1} of ${CONFIG.IMAGES_PER_ITERATION}, iteration ${currentIteration + 1}`}
        </span>
      </div>
      <p className="rating-question">{textTaskStatement}</p>
      <div className="rating-slider">
        <DiscreteSlider
          value={sliderValue}
          onChange={handleSliderChange}
          disabled={isTransition}
          aria-label={textTaskStatement || 'Similarity'}
        />
      </div>

      <div className="rating-actions">
        <Button
          variant="contained"
          onClick={() => {
            if (onSubmitRating) {
              onSubmitRating();
            }
          }}
          disabled={!hasChanged || isTransition || (free && !textSaved) || (tutorial && isEnoughTrials)}
        >
          {buttonSubmitFeedback}
        </Button>
        <Button
          variant="outlined"
          onClick={() => setSatisfyDialog(true)}
          disabled={(free && !textSaved) || (isTransition) || (currentIteration === 0)}
        >
          {buttonConfirmSatisfied}
        </Button>
        {skip}
      </div>

      <ConfirmDialog
        open={satisfyDialog}
        cancel={() => {
          setSatisfyDialog(false);
        }}
        confirm={() => {
          setSatisfyDialog(false);
          // Always notify parent so backend can mark the task satisfied
          onSatisfyChange(true);
          // In free mode, also show the completion dialog
          if (free) {
            setYourDoneDialog(true);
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
      <ClickIamSatisfiedButtoDialog
        open={clickIamSatisfiedDialog}
        cancel={() => {
          setClickIamSatisfiedDialog(false);
        }}
        onEnoughTrials={setIsEnoughTrials}
        tutorial={tutorial}
        uuid={uuid}
        taskid={taskid}
        iteration={iteration}
      />
    </div>
  );
});

export default RatingInput;