import React, { useState, useEffect, useRef } from 'react';
import TaskControls from './ImageRating/TaskControls';
import useTaskData from './ImageRating/useTaskData';
import { useSetTaskAndIteration } from '../hooks/useSetTaskAndIteration';
import { textTaskStatementTarget, textTaskStatementFree, textTask } from '../locales/en';
import { useFooter } from './FooterContext';
import { Typography, Box } from '@mui/material';
import IterateController from './ImageRating/IterateController';
import TextInput from './ImageRating/TextInput';

import {
    createTask,
    saveTaskDuration,
} from './ImageRating/api';


export default function ImageFreeComponent({ uuid, timer, debugging }) {
    const setTaskAndIteration = useSetTaskAndIteration();
    const { showMessage } = useFooter();

    const {
        taskId,
        setTaskId,
        setCurrentImages,
        currentImages
    } = useTaskData();

    const [showInitialImage, setShowInitialImage] = useState(true);
    const [textSaved, setTextSaved] = useState(false);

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

        // try {
        const data = await createTask(uuid);
        const newTaskId = data.taskId;

        setTaskId(newTaskId);
        localStorage.setItem('currentTaskId', newTaskId.toString());
        // setTaskDataInitialized(true);

        setTaskAndIteration(newTaskId, 0);

        showMessage("New task Created", `Task ${newTaskId} was successfully created. The iteration starts again at 0.`, "info");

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
            marginTop: '4rem',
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
            minHeight: 'calc(100vh - 4rem)',
            padding: { xs: '10px', sm: '20px', lg: '0' }
        }}>
            <Typography variant="h5" component="h3" sx={{
                marginBottom: '16px',
                fontSize: { xs: '1.2rem', sm: '1.5rem' },
                textAlign: 'center'
            }}>
                Study Tasks 13/13
            </Typography>

            <Box sx={{
                width: { xs: '100%', sm: '90%', lg: '77rem' },
                maxWidth: '77rem',
                textAlign: 'justify',
                marginBottom: { xs: '20px', lg: '20px' },
                padding: { xs: '0', lg: '0' }
            }}>
                <Typography
                    style={{ whiteSpace: "pre-line", lineHeight: 1.2 }}
                    variant="body1"
                    component="p"
                    sx={{
                        mb: 2,
                        fontSize: { xs: '0.9rem', sm: '1rem' }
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
                flexDirection: { xs: 'column', lg: 'row' },
                alignItems: { xs: 'center', lg: 'flex-start' },
                justifyContent: 'center',
                gap: { xs: '20px', lg: '20px' },
                width: '100%',
                maxWidth: { xs: '100%', lg: 'none' }
            }}>
                <TextInput
                    uuid={uuid}
                    taskId={taskId}
                    onSavedChange={setTextSaved}
                />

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