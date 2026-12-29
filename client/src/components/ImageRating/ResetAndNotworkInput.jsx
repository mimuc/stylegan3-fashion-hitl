import React, { useState, useImperativeHandle, forwardRef, useEffect } from 'react';
import { useNavigate } from "react-router-dom";
import { skipTask } from './api';
import { getCompletedPath } from './utils';
import SkipButton from './SkipButton';

const ResetAndNotworkInput = forwardRef(({ uuid, setLatestRating, onSubmitRating, onSatisfyChange, tutorial, free, currentIteration, textTaskStatement, isTransition, textSaved, handleSkip, taskId, timer }, ref) => {

    // Get current iteration from URL if not provided as prop
    const urlParams = new URLSearchParams(window.location.search);
    const urlIteration = parseInt(urlParams.get('iteration'), 10) || 0;
    const effectiveIteration = currentIteration !== undefined ? currentIteration : urlIteration;
    const [isMaxIteration, setIsMaxIteration] = useState(false);
    const navigate = useNavigate();

    console.log('[ResetAndNotworkInput] currentIteration prop:', currentIteration);
    console.log('[ResetAndNotworkInput] URL iteration:', urlIteration);
    console.log('[ResetAndNotworkInput] effective iteration:', effectiveIteration);


    const navigateOrSkip = async () => {
        if (taskId === 9) {
            try {
                // Capture task duration before navigating to free mode
                let taskDuration = null;
                if (timer && typeof timer.stop === 'function') {
                    taskDuration = timer.stop() * 1000; // Convert to milliseconds
                    console.log(`Task duration: ${taskDuration}ms for skipped Task ${taskId} (navigating to free)`);
                }

                // Skip current task with duration tracking
                await skipTask(uuid, taskId, taskDuration);
                console.log(`Task ${taskId} marked as discontinued with duration before navigating to free mode`);

                // navigate to free mode
                setIsMaxIteration(true);
                const currentUuid = new URLSearchParams(window.location.search).get('uuid');
                navigate(`/study/free?uuid=${currentUuid}&taskid=10&iteration=0`);
            } catch (error) {
                console.error('Error skipping task 9:', error);
                // Still navigate even if skip fails
                setIsMaxIteration(true);
                const currentUuid = new URLSearchParams(window.location.search).get('uuid');
                navigate(`/study/free?uuid=${currentUuid}&taskid=10&iteration=0`);
            }
            return;
        }
        else if (taskId === 10) {
            try {
                // Capture task duration for task 10 (final task)
                let taskDuration = null;
                if (timer && typeof timer.stop === 'function') {
                    taskDuration = timer.stop() * 1000;
                    console.log(`Task duration: ${taskDuration}ms for skipped Task ${taskId} (final task)`);
                }

                // Skip current task 
                await skipTask(uuid, taskId, taskDuration);
                console.log(`Task ${taskId} marked as discontinued with duration - navigating to completed`);

                // Navigate to completed page
                setIsMaxIteration(true);
                navigate(getCompletedPath());
            } catch (error) {
                console.error('Error skipping task 10:', error);
                // Still navigate to completed 
                setIsMaxIteration(true);
                navigate(getCompletedPath());
            }
            return;
        }
        else {
            handleSkip();
            setIsMaxIteration(false);
        }
    };

    return <SkipButton onSkip={navigateOrSkip} disabled={isTransition || (effectiveIteration <= 2) || tutorial} />;
});

export default ResetAndNotworkInput;
