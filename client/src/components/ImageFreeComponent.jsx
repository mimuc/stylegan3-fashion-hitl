import React, { useState, useEffect, useRef } from 'react';
import TaskControls from './ImageRating/TaskControls';
import useTaskData from './ImageRating/useTaskData';
import { useSetTaskAndIteration } from '../hooks/useSetTaskAndIteration';
import { textTaskStatementTarget, textTaskStatementFree, textTask } from '../locales/en';
import { useFooter } from './FooterContext';
import { Typography, Box, Button } from '@mui/material';
import IterateController from './ImageRating/IterateController';
import TextInput from './ImageRating/TextInput';
import { useNavigate } from "react-router-dom";

import {
    createTask,
    saveTaskDuration,
    skipTask
} from './ImageRating/api';


export default function ImageFreeComponent({ uuid, timer, debugging }) {
    const setTaskAndIteration = useSetTaskAndIteration();
    const { showMessage } = useFooter();
    const navigate = useNavigate();

    const {
        taskId,
        setTaskId,
        setCurrentImages,
        currentImages
    } = useTaskData();

    const [showInitialImage, setShowInitialImage] = useState(true);
    const [textSaved, setTextSaved] = useState(false);

    // Get current iteration from URL
    const urlParams = new URLSearchParams(window.location.search);
    const currentIteration = parseInt(urlParams.get('iteration'), 10) || 0;

    // Enforce taskId 13 for free mode (final task)
    useEffect(() => {
        if (!uuid) return;

        const urlParams = new URLSearchParams(window.location.search);
        const currentTaskId = urlParams.get('taskid');

        if (currentTaskId !== '13') {
            console.log('[ImageFreeComponent] Enforcing taskId 13 for free mode');
            setTaskId(13);
            localStorage.setItem('currentTaskId', '13');
            setTaskAndIteration(13, 0);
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
        // Do not create a new task after finishing free mode (task 13 is last)
        // Done dialog is shown by RatingInput; nothing else to do here
        showMessage("Completed", "Free task marked as done. No further images will be generated.", "info");
    };

    const handleSkip = async () => {
        try {
            // Capture task duration for task 13 (last task in free mode)
            let taskDuration = null;
            if (timer && typeof timer.stop === 'function') {
                taskDuration = timer.stop() * 1000; // Convert to milliseconds
                console.log(`Task duration: ${taskDuration}ms for skipped Task ${taskId} (final task)`);
            }

            // Skip current task with duration tracking
            await skipTask(uuid, taskId, taskDuration);
            console.log(`Task ${taskId} marked as discontinued with duration - navigating to completed`);

            // Navigate to completed page (final task)
            navigate(`/completed?uuid=${uuid}`);
        } catch (error) {
            console.error('Error skipping task 13:', error);
            // Still navigate to completed even if skip fails
            navigate(`/completed?uuid=${uuid}`);
        }
    };

    // Reset tasks
    const resetTaskId = async () => {
        if (window.confirm("Do you really want to delete all task data? This process cannot be undone.")) {

            // Immediately hide/clear current content to prevent flashing old images
            setCurrentImages([]);
            resetIndex();
            setTaskId(0);

            // Reset all other states
            setRatedImages({});

            // await deleteAllTasks();

            const taskData = await createTask(uuid);
            // const
            // Set new task ID first, before loading data
            setTaskId(taskData.taskId);
            localStorage.setItem('currentTaskId', taskData.taskId.toString());
            setTaskAndIteration(taskData.taskId, 0);

            showMessage("Confirmation", `New task with ID ${taskData.taskId} has been created.`, "info");

            if (timer && typeof timer.start === 'function') {
                timer.start();
                console.log(`Timer started for new Task ${taskData.taskId}`);
            }
            // } catch (error) {
            //     showMessage("Error", `Error during reset: ${error.message}`, "error");
            // }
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
            paddingTop: { xs: '3.5rem', sm: '3.5rem', lg: '3.5rem' }
        }}>
            <Typography variant="h3" component="h3" sx={{
                marginBottom: { xs: '8px', sm: '10px', lg: '16px' },
                fontSize: { xs: '1rem', sm: '1.1rem', lg: '1.5rem' },
                textAlign: 'center',
                fontFamily: 'Arial, sans-serif',
                fontWeight: 'bold'
            }}>
                Application Task 13/13
            </Typography>

            <Box sx={{
                width: { xs: '100%', sm: '87%', lg: '115%' },
                textAlign: 'justify',
                marginBottom: { xs: '15px', sm: '15px', lg: '20px' },
                padding: { xs: '0', sm: '0', lg: '0' },
                paddingRight: { sm: '1%' }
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
                    {textTask}
                </Typography>
            </Box>

            {debugging &&
                <TaskControls
                    uuid={uuid}
                    taskId={taskId}
                    onResetTasks={resetTaskId}
                    onToggleInitialImage={() => setShowInitialImage(prev => !prev)}
                    showInitialImage={showInitialImage}
                    debugging={debugging}
                />
            }

            <Box sx={{
                display: 'flex',
                flexDirection: { xs: 'column', sm: 'row', md: 'row', lg: 'row' },
                alignItems: { xs: 'center', sm: 'flex-start', md: 'flex-start', lg: 'flex-start' },
                justifyContent: 'center',
                gap: { xs: '15px', sm: '30px', md: '20px', lg: '25px' },
                width: { xs: '100%', sm: '95%', md: '77rem', lg: '77rem' },
                maxWidth: '77rem',

            }}>
                <Box sx={{ paddingRight: { xs: '0', sm: '3%' } }}>
                    <TextInput
                        uuid={uuid}
                        taskId={taskId}
                        onSavedChange={setTextSaved}
                    />
                    <Box sx={{
                        display: 'block',
                        marginTop: { xs: '1rem', sm: '2rem', lg: '1rem' },
                        textAlign: 'center',
                        padding: { xs: '10px', sm: '10px', lg: '15px' },
                        width: '100%'
                    }}>
                        <Button sx={{ lineHeight: 1, fontSize: '12px' }}
                            variant="contained"
                            color="white"
                            onClick={handleSkip}
                            disabled={currentIteration <= 2}
                        >
                            Skip task.
                        </Button>
                    </Box>
                </Box>
                <IterateController
                    uuid={uuid}
                    free={true}
                    taskId={taskId}
                    timer={timer}
                    saveTaskDuration={saveTaskDuration}
                    onSatisfyChange={handleSatisfyChange}
                    textSaved={textSaved}
                    textTaskStatement={textTaskStatementFree}
                />

            </Box>
        </Box>
    );
}