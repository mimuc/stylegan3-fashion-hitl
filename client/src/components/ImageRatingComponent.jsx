import React, { useState, useEffect, useRef } from 'react';
import ImageDisplayTarget from './ImageRating/ImageDisplayTarget';
import TaskControls from './ImageRating/TaskControls';
import useTaskData from './ImageRating/useTaskData';
import { useSetTaskAndIteration } from '../hooks/useSetTaskAndIteration';
import { textTaskStatementTarget, textTaskStatementFree } from '../locales/en';
import { useFooter } from './FooterContext';
import IterateController from './ImageRating/IterateController';
import { ratingText, rateTitle } from '../locales/en'
import { Typography, Box } from '@mui/material';
import ResetAndNotworkInput from './ImageRating/ResetAndNotworkInput';
import { getCompletedPath } from './ImageRating/utils';
import { useNavigate } from 'react-router-dom';

import {
    createTask,
    saveTaskDuration,
    deleteAllTasks,
    skipTask
} from './ImageRating/api';


export default function ImageRatingComponent({ uuid, timer, debugging, tutorial, free, standalone }) {
    const setTaskAndIteration = useSetTaskAndIteration();
    const { showMessage } = useFooter();
    const navigate = useNavigate();
    const {
        taskId,
        setTaskId,
        resetAllTaskData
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
            showMessage("Error", "Failed to skip task", "error");
        }
    };

    const resetTaskId = async () => {
        if (window.confirm("Do you really want to delete all task data? This process cannot be undone.")) {
            try {
                console.log('Starting reset process...');

                // Reset frontend state first
                resetAllTaskData();
                console.log('Frontend state reset complete');
                const deleteResult = await deleteAllTasks();
                console.log('deleteAllTasks result:', deleteResult);

                // Create new task
                console.log('Creating new task...');
                const taskData = await createTask(uuid);
                console.log('New task created:', taskData);

                // Set new task ID
                setTaskId(taskData.taskId);
                localStorage.setItem('currentTaskId', taskData.taskId.toString());
                setTaskAndIteration(taskData.taskId, 0);

                showMessage("Confirmation", `New task with ID ${taskData.taskId} has been created.`, "info");

                if (timer && typeof timer.start === 'function') {
                    timer.start();
                    console.log(`Timer started for new Task ${taskData.taskId}`);
                }
            } catch (error) {
                console.error('Error resetting tasks:', error);
                showMessage("Error", "Failed to reset tasks: " + error.message, "error");
            }
        }
    };

    return (
        <Box sx={{
            marginTop: { xs: '2rem', sm: '2rem', lg: '4rem' },
            marginLeft: 0,
            marginRight: 0,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: { xs: 'flex-start', lg: 'center' },
            fontSize: 'medium',
            width: '100%',
            maxWidth: '960px',
            textAlign: 'left',
            minHeight: { xs: 'auto', sm: 'auto', lg: 'calc(100vh - 4rem)' },
            padding: { xs: '8px', sm: '10px', lg: '0' },
            paddingTop: { xs: '3.5rem', sm: '3.5rem', lg: '2rem' }
        }}>
            {!tutorial && (
                <Box sx={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    marginBottom: { xs: '15px', sm: '15px', lg: '20px' }
                }}>
                    <Typography variant="h3" component="h3" sx={{
                        marginBottom: { xs: '8px', sm: '10px', lg: '16px' },
                        fontSize: { xs: '1rem', sm: '1.2rem', lg: '1.5rem' },
                        fontFamily: 'Arial, sans-serif',
                        fontWeight: 'bold'
                    }}>
                        {standalone ? rateTitle : `Application Task: ${taskId}/10`}
                    </Typography>
                    <Box sx={{
                        width: {
                            xs: '100%', sm: '70%', md: '77%', lg: '83%'
                        },
                        paddingLeft: { xs: '14px', sm: '2%', lg: '0' },
                        textAlign: 'justify'
                    }}>
                        <Typography
                            style={{ whiteSpace: "pre-line", lineHeight: 1.2 }}
                            variant="body1"
                            component="p"
                            sx={{
                                mb: { xs: 1, sm: 1.5, lg: 2 },
                                fontSize: { xs: '0.8rem', sm: '0.9rem', lg: '1rem' }
                            }}
                        >
                            {ratingText}
                        </Typography>
                    </Box>
                </Box>
            )}
            {debugging && (
                <TaskControls
                    uuid={uuid}
                    taskId={taskId}
                    onResetTasks={resetTaskId}
                    onToggleInitialImage={() => setShowInitialImage(prev => !prev)}
                    showInitialImage={showInitialImage}
                    debugging={debugging}
                />
            )}
            <Box sx={{
                display: 'flex',
                flexDirection: { xs: 'column', sm: 'row', md: 'row', lg: 'row' },
                alignItems: { xs: 'center', sm: 'flex-start', md: 'flex-start', lg: 'flex-start' },
                justifyContent: 'center',
                gap: { xs: '20px', sm: '15px', md: '15px', lg: '20px' },
                width: { xs: '100%', sm: '90%', lg: '100%' },
                maxWidth: { xs: '100%', sm: 'none', md: 'none', lg: 'none' }
            }}>
                <Box sx={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    marginBottom: { xs: '15px', sm: '15px', lg: '20px' }
                }}>
                    <ImageDisplayTarget
                        uuid={uuid}
                        taskId={taskId}
                        tutorial={tutorial}
                        free={free}
                    />
                    <ResetAndNotworkInput
                        uuid={uuid}
                        taskId={taskId}
                        tutorial={tutorial}
                        free={free}
                        timer={timer}
                        saveTaskDuration={saveTaskDuration}
                        onSatisfyChange={handleSatisfyChange}
                        handleSkip={handleSkip}
                        isTransition={isTransition}
                    />
                </Box>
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
                />
            </Box>
        </Box>

    );
}