import React, { useState, useEffect, useRef } from 'react';
import { Dialog, DialogActions, DialogContent, DialogContentText, DialogTitle, Button } from '@mui/material';
import ImageDisplayTarget from './ImageRating/ImageDisplayTarget';
import ImageDisplay from './ImageRating/ImageDisplay';
import RatingInput from './ImageRating/RatingInput';
import TaskControls from './ImageRating/TaskControls';
import useTaskData from './ImageRating/useTaskData';
import { useSetTaskAndIteration } from '../hooks/useSetTaskAndIteration';
import {textTaskStatementTarget, textTaskStatementFree} from '../locales/en';
import { useFooter } from './FooterContext';

import IterateController, { useIterationControl } from './ImageRating/IterateController';

import {
    createTask,
    submitRating,
    sendLSLMarker,
    deleteAllTasks,
    saveTaskDuration,
} from './ImageRating/api';


export default function ImageRatingComponent({ uuid, timer, debugging }) {
    const setTaskAndIteration = useSetTaskAndIteration();
    const { showMessage } = useFooter();

    const {
        taskId,
        setTaskId,
        currentImages,
        setCurrentImages,
    } = useTaskData();
    
    const [showPreview, setShowPreview] = useState(false);
    const [previewTimer, setPreviewTimer] = useState(null);
    const [showInitialImage, setShowInitialImage] = useState(true);
    const [imageReloadKey, setImageReloadKey] = useState(Date.now());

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

        // Removed page reload - this was causing image jumping
        // } catch (error) {
        // showMessage("Error", "There was an error creating a new task. Please try again.", "error");
        // }
    };

    // Reset tasks
    const resetTaskId = async () => {
        if (window.confirm("Do you really want to delete all task data? This process cannot be undone.")) {

            // Immediately hide/clear current content to prevent flashing old images
            setCurrentImages([]);
            setCurrentImageIndex(0);
            setTaskId(0);

            // Reset all other states
            setRatedImages({});
            setHasRated(false);
            // setNewRating(0);

            await deleteAllTasks();
            // Randomize initial images order to reshuffle tasks
            // try {
            //     await randomizeInitialImages();
            /// jsonify({"status": "success", "count": len(temp_names), "dir": public_dir, "final_names": [f"{i}.png" for i in range(0, len(temp_names))]})
            //     // target image reload by updating cache version & reload key
            //     try {
            //         localStorage.setItem('initialsVersion', Date.now().toString());
            //         setImageReloadKey(Date.now()); // re-render of ImageDisplayTarget
            //     } catch (e) { }
            // } catch (e) { /* ignore */ }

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
        <div className='main'>

            { debugging && 
                <TaskControls
                    uuid={uuid}
                    taskId={taskId}
                    onResetTasks={resetTaskId}
                    onToggleInitialImage={() => setShowInitialImage(prev => !prev)}
                    showInitialImage={showInitialImage}
                    debugging={debugging}
                />
             }
            <div className='rowFlex'>
                <ImageDisplayTarget
                    uuid={uuid}
                    taskId={taskId}
                    key={imageReloadKey}
                />

                <IterateController uuid={uuid}
                    taskId={taskId}
                    timer={timer}
                    saveTaskDuration={saveTaskDuration}
                    onSatisfyChange={handleSatisfyChange}
                    textTaskStatement={taskId === "13" || taskId === 13 ? textTaskStatementFree : textTaskStatementTarget}/>
            </div>
        </div>
    );
}