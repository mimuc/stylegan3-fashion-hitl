import React, { useState, useEffect, useRef } from 'react';
import { Dialog, DialogActions, DialogContent, DialogContentText, DialogTitle, Button } from '@mui/material';
import ImageDisplayTarget from './ImageDisplayTarget';
import ImageDisplay from './ImageDisplay';
import RatingInput from './RatingInput';
import TaskControls from './TaskControls';
import useTaskData from './useTaskData';

import IterateController, { useIterationControl } from './IterateController';

import {
    createTask,
    submitRating,
    sendLSLMarker,
    deleteAllTasks,
    saveTaskDuration,
    randomizeInitialImages,
} from './api';
import { updateUrlWithTaskAndIteration } from './utils';

export default function ImageRatingComponent({ timer, uuid }) {
    const {
        taskId,
        setTaskId,
        currentIteration,
        setCurrentIteration,
        currentImages,
        setCurrentImages,
        ratedImages,
        setRatedImages,
        imagesLoaded,
        loadTaskData,
        loadSpecificTaskIteration,
        taskDataInitialized,
        setTaskDataInitialized
    } = useTaskData();


    const [currentImageIndex, setCurrentImageIndex] = useState(0);
    const [newRating, setNewRating] = useState(0);
    const [count, setCount] = useState(0);
    const [hasRated, setHasRated] = useState(false);
    const [openAlert, setOpenAlert] = useState(false);
    const [alertMessage, setAlertMessage] = useState("");
    const [alertTitle, setAlertTitle] = useState("");
    const [isResetting, setIsResetting] = useState(false);
    const [showPreview, setShowPreview] = useState(false);
    const [previewTimer, setPreviewTimer] = useState(null);
    const [showInitialImage, setShowInitialImage] = useState(true);
    const [imageReloadKey, setImageReloadKey] = useState(Date.now());

    // Start 3 second image preview
    // const startImage3sec = () => {
    //     setShowPreview(true);
    //     clearTimeout(previewTimer);
    //     const timer = setTimeout(() => {
    //         setShowPreview(false);
    //     }, 3000);
    //     setPreviewTimer(timer);
    // };

    // useEffect(() => {
    //     if (imagesLoaded && currentImages.length > 0 && !showPreview) {
    //         console.log("Starte ersten 3-sec-eeg-Zyklus...");
    //         setTimeout(() => {
    //             startImage3sec();
    //         }, 1000);
    //     }
    // }, [imagesLoaded, currentImages.length]);

    // useEffect(() => {
    //     if (imagesLoaded && currentImages.length > 0) {
    //         startImage3sec();
    //     }
    // }, [imagesLoaded, currentImages, currentImageIndex]);

    // Centralize iteration control via hook
    const { addIteration } = useIterationControl(taskId, setCurrentIteration);

    // Track decision time: when an image becomes visible until it is rated
    const shownAtRef = useRef(null);
    useEffect(() => {
        // Reset start time whenever the visible image changes
        shownAtRef.current = performance.now();
    }, [currentImages, currentImageIndex]);

    // Add rating
    const handleAddRating = async () => {
        const imageKey = `${currentIteration}_${currentImageIndex}`;
        const ratingValue = newRating === 0 ? 0 : newRating;
        setRatedImages(prev => ({ ...prev, [imageKey]: true }));
        const isUpdatingRating = ratedImages[imageKey];

        try {
            const decisionTimeMs = Math.round(performance.now() - (shownAtRef.current || performance.now()));
            const data = await submitRating({
                rating: ratingValue,
                imageIndex: currentImageIndex,
                iteration: currentIteration,
                taskId: taskId,
                isUpdate: isUpdatingRating,
                forceIteration: currentIteration,
                decision_time_ms: decisionTimeMs,
            });

            if (data.navigateToHighest && data.highestIteration !== undefined) {
                setTimeout(() => {
                    loadSpecificTaskIteration(taskId, data.highestIteration);
                }, 500);
                return;
            }

            if (!isUpdatingRating) {
                const newCount = count + 1;
                setCount(newCount);
            }

            setHasRated(true);

            if (count === 3) {
                if (data.newImagesAvailable && data.images) {
                    const serverImages = data.images.map(
                        img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                    );

                    // Set everything together in the setTimeout to avoid timing issues
                    setTimeout(() => {
                        setCurrentImages(serverImages); // Move this inside setTimeout
                        addIteration();
                        setCount(0);
                        setCurrentImageIndex(0);
                        setNewRating(0);
                        setHasRated(false);
                    }, 500);

                } else {
                    addIteration();
                    setCount(0);
                    const nextIndex = (currentImageIndex + 1) % currentImages.length;
                    setCurrentImageIndex(nextIndex);
                    setNewRating(0);
                    setHasRated(false);
                }
            } else {
                const nextIndex = (currentImageIndex + 1) % currentImages.length;
                setCurrentImageIndex(nextIndex);
                setNewRating(0);
                setHasRated(false);
                // setTimeout(() => {
                //     startImage3sec();
                // }, 500);
            }
        } catch (error) {
            console.error("Error sending rating:", error);
        }
    };

    // "No Opinion" Button
    const handleNoOpinion = async () => {
        const imageKey = `${currentIteration}_${currentImageIndex}`;
        if (ratedImages[imageKey]) {
            setCurrentImageIndex((prevIndex) => (prevIndex + 1) % currentImages.length);
            setNewRating(0);
            return;
        }

        setRatedImages(prev => ({ ...prev, [imageKey]: true }));
        const isUpdatingRating = ratedImages[imageKey];

        try {
            //decision time is ms so decision time 2422 would be 2.422 ms
            const decisionTimeMs = Math.round(performance.now() - (shownAtRef.current || performance.now()));
            const data = await submitRating({
                rating: "NaN",
                imageIndex: currentImageIndex,
                iteration: currentIteration,
                taskId: taskId,
                isUpdate: isUpdatingRating,
                forceIteration: currentIteration,
                decision_time_ms: decisionTimeMs,
            });

            if (data.navigateToHighest && data.highestIteration !== undefined) {
                setTimeout(() => {
                    loadSpecificTaskIteration(taskId, data.highestIteration);
                }, 500);
                return;
            }

            if (!isUpdatingRating) {
                const newCount = count + 1;
                setCount(newCount);
            }

            setHasRated(true);
            const nextIndex = (currentImageIndex + 1) % currentImages.length;
            setCurrentImageIndex(nextIndex);
            setNewRating(0);
            setHasRated(false);

            // setTimeout(() => {
            //     startImage3sec();
            // }, 500);

            if (count === 3) {
                if (data.newImagesAvailable && data.images) {
                    const newServerImages = data.images.map(
                        img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                    );
                    // Set images and iteration together to avoid timing issues
                    setCurrentImages(newServerImages);
                    addIteration();
                    setCount(0);
                } else {
                    addIteration();
                    setCount(0);
                }
            }
        } catch (error) {
            console.error("Error sending 'no opinion':", error);
        }
    };

    // Create new task
    const handleNewTask = async () => {
        setIsResetting(true);
        setCurrentImages([]);
        setCurrentImageIndex(0);

        let duration = 0;
        if (timer && typeof timer.stop === 'function') {
            duration = timer.stop();
            console.log(`Timer stopped after ${duration} seconds for Task ${taskId}`);

            try {
                await saveTaskDuration(taskId, duration);
                console.log(`Timer duration (${duration}s) for Task ${taskId} successfully saved`);
            } catch (error) {
                console.error("Error saving timer duration:", error);
            }
        }

        try {
            const data = await createTask();
            const newTaskId = data.taskId;


            setTaskId(newTaskId);
            localStorage.setItem('currentTaskId', newTaskId.toString());
            setRatedImages({});
            setTaskDataInitialized(true);
            setCurrentIteration(0);
            setCount(0);
            setCurrentImageIndex(0);
            setHasRated(false);
            setNewRating(0);

            updateUrlWithTaskAndIteration(newTaskId, 0);

            // Load the new images after setting states
            await loadTaskData(newTaskId);

            setIsResetting(false);
            setAlertTitle("New task Created");
            setAlertMessage(`Task ${newTaskId} was successfully created. The iteration starts again at 0.`);

            // Start timer 
            if (timer && typeof timer.start === 'function') {
                timer.start();
                console.log(`Timer started for new Task ${newTaskId}`);
            }

            // Removed page reload - this was causing image jumping
        } catch (error) {
            setAlertTitle("Error");
            setAlertMessage("There was an error creating a new task. Please try again.");
            setOpenAlert(true);
            setIsResetting(false);
        }
    };

    // Reset tasks
    const resetTaskId = async () => {
        if (window.confirm("Do you really want to delete all task data? This process cannot be undone.")) {
            setIsResetting(true);

            // Immediately hide/clear current content to prevent flashing old images
            setCurrentImages([]);
            setCurrentImageIndex(0);
            setTaskId(null);

            // Reset all other states
            setRatedImages({});
            setCurrentIteration(0);
            setCount(0);
            setHasRated(false);
            setNewRating(0);

            try {
                await deleteAllTasks();
                // Randomize initial images order to reshuffle tasks
                try {
                    await randomizeInitialImages();
                    // target image reload by updating cache version & reload key
                    try {
                        localStorage.setItem('initialsVersion', Date.now().toString());
                        setImageReloadKey(Date.now()); // re-render of ImageDisplayTarget
                    } catch (e) { }
                } catch (e) { /* ignore */ }

                const taskData = await createTask();

                // Set new task ID first, before loading data
                setTaskId(taskData.taskId);
                localStorage.setItem('currentTaskId', taskData.taskId.toString());
                updateUrlWithTaskAndIteration(taskData.taskId, 0);

                // Load the new task data
                await loadTaskData(taskData.taskId);

                setAlertTitle("Confirmation");
                setAlertMessage(`New task with ID ${taskData.taskId} has been created.`);
                setOpenAlert(true);

                if (timer && typeof timer.start === 'function') {
                    timer.start();
                    console.log(`Timer started for new Task ${taskData.taskId}`);
                }

                setIsResetting(false);
            } catch (error) {
                console.error("Error during reset:", error);
                setAlertTitle("Error");
                setAlertMessage(`Error during reset: ${error.message}`);
                setOpenAlert(true);
                setIsResetting(false);
            }
        }
    };

    // Close alert
    const handleCloseAlert = () => setOpenAlert(false);

    return (
        <div style={{
            marginTop: '4rem',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            width: '100%',
        }}>
            <IterateController uuid={uuid}
                taskId={taskId} />
            <TaskControls
                taskId={taskId}
                onCreateNewTask={handleNewTask}
                onResetTasks={resetTaskId}
                onToggleInitialImage={() => setShowInitialImage(prev => !prev)}
                showInitialImage={showInitialImage}
            />
            <div className='rowFlex'>
                {currentIteration < 13 && (
                    <ImageDisplayTarget
                        currentImages={currentImages}
                        currentImageIndex={currentImageIndex}
                        taskId={taskId}
                        currentIteration={currentIteration}
                        key={imageReloadKey}
                    />
                )}

                <ImageDisplay
                    currentImages={currentImages}
                    currentImageIndex={currentImageIndex}
                    showPreview={showPreview}
                    taskId={taskId}
                />
            </div>

            <RatingInput
                newRating={newRating}
                setNewRating={setNewRating}
                onSubmitRating={handleAddRating}
                onNoOpinion={handleNoOpinion}
                onCreateNewTask={handleNewTask}
            />


            <Dialog
                open={openAlert}
                onClose={handleCloseAlert}
                aria-labelledby="alert-dialog-title"
                aria-describedby="alert-dialog-description"
            >
                <DialogTitle id="alert-dialog-title">
                    {alertTitle || "Notice"}
                </DialogTitle>
                <DialogContent>
                    <DialogContentText id="alert-dialog-description">
                        {alertMessage || "An error occurred."}
                    </DialogContentText>
                </DialogContent>
                <DialogActions>
                    <Button onClick={handleCloseAlert} color="primary" autoFocus>
                        OK
                    </Button>
                </DialogActions>
            </Dialog>
        </div>
    );
}