import React, { useState, useEffect, useRef } from 'react';
import ImageDisplayTarget from './ImageRating/ImageDisplayTarget';
import TaskControls from './ImageRating/TaskControls';
import useTaskData from './ImageRating/useTaskData';
import { useSetTaskAndIteration } from '../hooks/useSetTaskAndIteration';
import { textTaskStatementTarget, textTaskStatementFree } from '../locales/en';
import { useFooter } from './FooterContext';
import IterateController from './ImageRating/IterateController';
import { ratingText, rateHeading } from '../locales/en'
import RatingPage from './ImageRating/RatingPage';
import ResetAndNotworkInput from './ImageRating/ResetAndNotworkInput';
import { getCompletedPath } from './ImageRating/utils';
import { useNavigate } from 'react-router-dom';

import {
    createTask,
    saveTaskDuration,
    skipTask
} from './ImageRating/api';


export default function ImageRatingComponent({ uuid, timer, debugging, tutorial, free, standalone, title, lead }) {
    const setTaskAndIteration = useSetTaskAndIteration();
    const { showMessage } = useFooter();
    const navigate = useNavigate();
    const {
        taskId,
        setTaskId
    } = useTaskData();

    const [showInitialImage, setShowInitialImage] = useState(true);
    const [isTransition, setIsTransition] = useState(false);

    // Enforce correct task IDs for tutorial and rating modes
    useEffect(() => {
        if (!uuid) return;

        const urlParams = new URLSearchParams(window.location.search);
        const currentTaskId = urlParams.get('taskid');
        const shouldUpdateTaskId = tutorial
            ? currentTaskId !== '0'
            : !free && (currentTaskId === '0' || currentTaskId === null);

        if (shouldUpdateTaskId) {
            const newTaskId = tutorial ? 0 : 1;
            setTaskId(newTaskId);
            localStorage.setItem('currentTaskId', newTaskId.toString());
            setTaskAndIteration(newTaskId, 0);
        }
    }, [tutorial, free, uuid, setTaskId, setTaskAndIteration]);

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

        // Only one task outside of the study
        if (standalone) {
            navigate(getCompletedPath());
            return;
        }

        // try {
        const data = await createTask(uuid);
        const newTaskId = data.taskId;

        setTaskId(newTaskId);
        localStorage.setItem('currentTaskId', newTaskId.toString());
        // setTaskDataInitialized(true);

        setTaskAndIteration(newTaskId, 0);

        showMessage("New task Created", `Task ${newTaskId} was successfully created. The iteration starts again at 0.`, "info");

    };

    const handleSkip = async () => {
        try {
            // Capture task duration before skipping
            let taskDuration = null;
            if (timer && typeof timer.stop === 'function') {
                taskDuration = timer.stop() * 1000; // Convert to milliseconds
                console.log(`Task duration: ${taskDuration}ms for skipped Task ${taskId}`);
            }

            // First, skip the current task (adds the discontinued flag) with duration
            await skipTask(uuid, taskId, taskDuration);

            if (standalone) {
                navigate(getCompletedPath());
                return;
            }

            // Then create a new task (just like handleSatisfyChange)
            const data = await createTask(uuid);
            const newTaskId = data.taskId;

            setTaskId(newTaskId);
            localStorage.setItem('currentTaskId', newTaskId.toString());

            setTaskAndIteration(newTaskId, 0);

            showMessage("Task Skipped", `Task ${taskId} was skipped and marked as discontinued. New task ${newTaskId} created.`, "info");

        } catch (error) {
            console.error('Error skipping task:', error);
            showMessage("Error", "The dress could not be skipped. Please try again.", "error");
        }
    };

    return (
        <RatingPage
            title={title || (standalone ? rateHeading : `Dress ${taskId} of 10`)}
            lead={lead || <p>{ratingText}</p>}
        >
            {debugging && (
                <TaskControls
                    uuid={uuid}
                    taskId={taskId}
                    onToggleInitialImage={() => setShowInitialImage(prev => !prev)}
                    showInitialImage={showInitialImage}
                    debugging={debugging}
                />
            )}
            <IterateController
                uuid={uuid}
                taskId={taskId}
                timer={timer}
                tutorial={tutorial}
                free={free}
                standalone={standalone}
                saveTaskDuration={saveTaskDuration}
                onSatisfyChange={handleSatisfyChange}
                textTaskStatement={taskId === "10" || taskId === 10 ? textTaskStatementFree : textTaskStatementTarget}
                isTransition={isTransition}
                setIsTransition={setIsTransition}
                reference={<ImageDisplayTarget uuid={uuid} taskId={taskId} />}
                skip={!tutorial && (
                    <ResetAndNotworkInput
                        uuid={uuid}
                        taskId={taskId}
                        timer={timer}
                        handleSkip={handleSkip}
                        isTransition={isTransition}
                    />
                )}
            />
        </RatingPage>
    );
}
