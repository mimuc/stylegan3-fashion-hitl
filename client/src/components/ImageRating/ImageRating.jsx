import React, { useState, useEffect, useRef } from 'react';
import { Dialog, DialogActions, DialogContent, DialogContentText, DialogTitle, Button } from '@mui/material';
import ImageDisplay from './ImageDisplay';
import RatingInput from './RatingInput';
import TaskControls from './TaskControls';
import createTimer from './Timer';
import useTaskData from './useTaskData';

import { ConfirmDialog } from './ConfirmDialog';
import {
    createTask,
    submitRating,
    sendLSLMarker,
    deleteAllTasks,
    saveTaskDuration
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

    // 3 Sekunden Bildvorschau starten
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

    // Iteration erhöhen
    const addIteration = () => {
        setCurrentIteration(prevIteration => {
            const newIteration = prevIteration + 1;
            updateUrlWithTaskAndIteration(taskId, newIteration);
            return newIteration;
        });
    };

    // Bewertung hinzufügen
    const handleAddRating = async () => {
        const imageKey = `${currentIteration}_${currentImageIndex}`;
        const ratingValue = newRating === 0 ? 0 : newRating;
        setRatedImages(prev => ({ ...prev, [imageKey]: true }));
        const isUpdatingRating = ratedImages[imageKey];

        try {
            const data = await submitRating({
                rating: ratingValue,
                imageIndex: currentImageIndex,
                iteration: currentIteration,
                taskId: taskId,
                isUpdate: isUpdatingRating,
                forceIteration: currentIteration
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

    // "Keine Meinung" Button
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
            const data = await submitRating({
                rating: "NaN",
                imageIndex: currentImageIndex,
                iteration: currentIteration,
                taskId: taskId,
                isUpdate: isUpdatingRating,
                forceIteration: currentIteration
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

    // Neuen Task erstellen
    const handleNewTask = async () => {
        setIsResetting(true);
        let duration = 0;
        if (timer && typeof timer.stop === 'function') {
            duration = timer.stop();
            console.log(`Timer gestoppt nach ${duration} Sekunden für Task ${taskId}`);

            try {
                await saveTaskDuration(taskId, duration);
                console.log(`Timer-Dauer (${duration}s) für Task ${taskId} erfolgreich gespeichert`);
            } catch (error) {
                console.error("Fehler beim Speichern der Timer-Dauer:", error);
            }
        }

        try {
            const data = await createTask();
            const newTaskId = data.taskId;

            // First load the new images BEFORE updating UI states
            const imageData = await loadTaskData(newTaskId);

            // Only after images are loaded, update the states
            localStorage.setItem('currentTaskId', newTaskId.toString());
            setTaskId(newTaskId);
            setRatedImages({});
            setTaskDataInitialized(true);
            setCurrentIteration(0);
            setCount(0);
            setCurrentImageIndex(0);
            setHasRated(false);
            setNewRating(0);

            updateUrlWithTaskAndIteration(newTaskId, 0);

            setIsResetting(false);
            setAlertTitle("New task Created");
            setAlertMessage(`Task ${newTaskId} was successfully created. The iteration starts again at 0.`);

            // Start timer 
            if (timer && typeof timer.start === 'function') {
                timer.start();
                console.log(`Timer gestartet für neuen Task ${newTaskId}`);
            }

            // Removed page reload - this was causing image jumping
        } catch (error) {
            setAlertTitle("Error");
            setAlertMessage("There was an error creating a new task. Please try again.");
            setOpenAlert(true);
            setIsResetting(false);
        }
    };

    // Tasks zurücksetzen
    const resetTaskId = async () => {
        if (window.confirm("Do you really want to delete all task data? This process cannot be undone.")) {
            setIsResetting(true);
            setRatedImages({});
            setCurrentIteration(0);
            setCount(0);
            setCurrentImageIndex(0);
            setHasRated(false);
            setNewRating(0);

            updateUrlWithTaskAndIteration(1, 0);

            try {
                await deleteAllTasks();
                const taskData = await createTask();

                setAlertTitle("Confirmation");
                setAlertMessage(`New task with ID ${taskData.taskId} has been created. The page will reload now.`);
                setOpenAlert(true);

                localStorage.setItem('currentTaskId', taskData.taskId.toString());


                if (timer && typeof timer.start === 'function') {
                    timer.start();
                    console.log(`Timer gestartet für neuen Task ${taskData.taskId}`);
                }

                setTimeout(() => {
                    window.location.href = `${window.location.origin}${window.location.pathname}?taskid=${taskData.taskId}&iteration=0`;
                }, 2000);
            } catch (error) {
                console.error("Fehler beim Zurücksetzen:", error);
                setAlertTitle("Error");
                setAlertMessage(`Fehler beim Zurücksetzen: ${error.message}`);
                setOpenAlert(true);
                setIsResetting(false);
            }
        }
    };

    // Alert schließen
    const handleCloseAlert = () => setOpenAlert(false);

    return (
        <div style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            width: '100%',
        }}>
            <TaskControls
                taskId={taskId}
                onCreateNewTask={handleNewTask}
                onResetTasks={resetTaskId}
                onToggleInitialImage={() => setShowInitialImage(prev => !prev)}
                showInitialImage={showInitialImage}
            />
            <div style={{
                position: 'relative',
                width: '100%',
                maxWidth: '600px',
                marginBottom: '20px',
                padding: '10px',
                display: 'flex',
                flexDirection: 'column',
            }} />

            <div style={{
                position: 'relative',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                width: '100%',
                maxWidth: '600px'
            }}>
                <ImageDisplay
                    currentImages={currentImages}
                    currentImageIndex={currentImageIndex}
                    showPreview={showPreview}
                    taskId={taskId}
                />
            </div>

            {/* {!showPreview && ( */}
            <RatingInput
                newRating={newRating}
                setNewRating={setNewRating}
                onSubmitRating={handleAddRating}
                onNoOpinion={handleNoOpinion}
                onCreateNewTask={handleNewTask}
            />
            {/* )} */}

            <Dialog
                open={openAlert}
                onClose={handleCloseAlert}
                aria-labelledby="alert-dialog-title"
                aria-describedby="alert-dialog-description"
            >
                <DialogTitle id="alert-dialog-title">
                    {alertTitle || "Hinweis"}
                </DialogTitle>
                <DialogContent>
                    <DialogContentText id="alert-dialog-description">
                        {alertMessage || "Es ist ein Fehler aufgetreten."}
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