import React, { useState, useEffect, useRef } from 'react';
import TaskControls from './ImageRating/TaskControls';
import useTaskData from './ImageRating/useTaskData';
import { useSetTaskAndIteration } from '../hooks/useSetTaskAndIteration';
import { textTaskStatementFree, textTask, freeHeading } from '../locales/en';
import { useFooter } from './FooterContext';
import RatingPage from './ImageRating/RatingPage';
import SkipButton from './ImageRating/SkipButton';
import IterateController from './ImageRating/IterateController';
import TextInput from './ImageRating/TextInput';
import { getCompletedPath } from './ImageRating/utils';
import { useNavigate } from "react-router-dom";

import {
    saveTaskDuration,
    skipTask
} from './ImageRating/api';


export default function ImageFreeComponent({ uuid, timer, debugging, standalone }) {
    const setTaskAndIteration = useSetTaskAndIteration();
    const { showMessage } = useFooter();
    const navigate = useNavigate();

    const {
        taskId,
        setTaskId
    } = useTaskData();

    const [showInitialImage, setShowInitialImage] = useState(true);
    const [textSaved, setTextSaved] = useState(false);
    const [isTransition, setIsTransition] = useState(false);

    // Get current iteration from URL
    const urlParams = new URLSearchParams(window.location.search);
    const currentIteration = parseInt(urlParams.get('iteration'), 10) || 0;
    console.log(currentIteration)

    useEffect(() => {
        if (!uuid) return;

        const urlParams = new URLSearchParams(window.location.search);
        const currentTaskId = urlParams.get('taskid');
        console.log(currentTaskId)

        if (currentTaskId !== '10') {
            console.log('[ImageFreeComponent] Enforcing taskId 10 for free mode');
            setTaskId(10);
            localStorage.setItem('currentTaskId', '10');
            setTaskAndIteration(10, 0);
        }
    }, [uuid, setTaskId, setTaskAndIteration]);

    /** 
     * Handles changes to the "satisfied" state for the task.
     *
     * This function is called when the user clicks the
     * "I'm satisfied" button or cancels the satisfaction dialog.
     * @async
     * @param {boolean} satisfied - Whether the user is satisfied with the current design.
     *   - `true` → user has confirmed satisfaction and the dialog should close.
     *   - `false` → user canceled or wants to continue iterating.
     * @returns {Promise<void>} Resolves when the satisfaction change is fully processed.
     */
    const handleSatisfyChange = async (satisfied) => {
        if (!satisfied) {
            return;
        }

        showMessage("Completed", "Free task marked as done. No further images will be generated.", "info");
    };

    const handleSkip = async () => {
        try {

            let taskDuration = null;
            if (timer && typeof timer.stop === 'function') {
                taskDuration = timer.stop() * 1000; // Convert to milliseconds
                console.log(`Task duration: ${taskDuration}ms for skipped Task ${taskId} (final task)`);
            }

            // Skip current task with duration tracking
            await skipTask(uuid, taskId, taskDuration);
            console.log(`Task ${taskId} marked as discontinued with duration - navigating to completed`);

            // Navigate to completed page (final task)
            navigate(getCompletedPath());
        } catch (error) {
            console.error('Error skipping task 13:', error);
            // Still navigate to completed even if skip fails
            navigate(getCompletedPath());
        }
    };

    return (
        <RatingPage title={standalone ? freeHeading : 'Dress 10 of 10'} lead={<p>{textTask}</p>}>
            {debugging &&
                <TaskControls
                    uuid={uuid}
                    taskId={taskId}
                    onToggleInitialImage={() => setShowInitialImage(prev => !prev)}
                    showInitialImage={showInitialImage}
                    debugging={debugging}
                />
            }
            <IterateController
                uuid={uuid}
                free={true}
                standalone={standalone}
                taskId={taskId}
                timer={timer}
                saveTaskDuration={saveTaskDuration}
                onSatisfyChange={handleSatisfyChange}
                textSaved={textSaved}
                textTaskStatement={textTaskStatementFree}
                setIsTransition={setIsTransition}
                reference={<TextInput uuid={uuid} taskId={taskId} onSavedChange={setTextSaved} />}
                skip={<SkipButton onSkip={handleSkip} disabled={isTransition || currentIteration <= 2} />}
            />
        </RatingPage>
    );
}
