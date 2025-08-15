import React, { useState, useEffect, useRef } from 'react';
import { updateUrlWithTaskAndIteration } from './utils';
import ImageDisplay from './ImageDisplay';
import RatingInput from './RatingInput';
import { useFooter } from "../FooterContext";
import { submitRating, getTaskData, getInitialImages, getTaskImages } from './api';

// Central iteration control hook - manages iteration state and URL updates
export function useIterationControl(taskId, setCurrentIteration) {
    const addIteration = () => {
        setCurrentIteration(prev => {
            const next = prev + 1;
            updateUrlWithTaskAndIteration(taskId, next);
            return next;
        });
    };

    return { addIteration };
}

export default function IterateController({ uuid, taskId, timer, saveTaskDuration, onSatisfyChange, textTaskStatement }) {
    const { showMessage } = useFooter();

    const [currentImageIndex, setCurrentImageIndex] = useState(0);
    const [count, setCount] = useState(0);
    const [newRating, setNewRating] = useState(0);
    const [ratedImages, setRatedImages] = useState({});
    const [hasRated, setHasRated] = useState(false);

    const [currentIteration, setCurrentIteration] = useState(0);
    const [currentImages, setCurrentImages] = useState([]);
    const [imagesLoaded, setImagesLoaded] = useState(false);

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


    // // "No Opinion" Button
    // const handleNoOpinion = async () => {
    //     const imageKey = `${currentIteration}_${currentImageIndex}`;
    //     if (ratedImages[imageKey]) {
    //         setCurrentImageIndex((prevIndex) => (prevIndex + 1) % currentImages.length);
    //         setNewRating(0);
    //         return;
    //     }

    //     setRatedImages(prev => ({ ...prev, [imageKey]: true }));
    //     const isUpdatingRating = ratedImages[imageKey];

    //     try {
    //         //decision time is ms so decision time 2422 would be 2.422 ms
    //         const decisionTimeMs = Math.round(performance.now() - (shownAtRef.current || performance.now()));
    //         const data = await submitRating({
    //             rating: "NaN",
    //             imageIndex: currentImageIndex,
    //             iteration: currentIteration,
    //             taskId: taskId,
    //             isUpdate: isUpdatingRating,
    //             forceIteration: currentIteration,
    //             decision_time_ms: decisionTimeMs,
    //         });

    //         if (data.navigateToHighest && data.highestIteration !== undefined) {
    //             setTimeout(() => {
    //                 loadSpecificTaskIteration(taskId, data.highestIteration);
    //             }, 500);
    //             return;
    //         }

    //         if (!isUpdatingRating) {
    //             const newCount = count + 1;
    //             setCount(newCount);
    //         }

    //         setHasRated(true);
    //         const nextIndex = (currentImageIndex + 1) % currentImages.length;
    //         setCurrentImageIndex(nextIndex);
    //         setNewRating(0);
    //         setHasRated(false);

    //         // setTimeout(() => {
    //         //     startImage3sec();
    //         // }, 500);

    //         if (count === 3) {
    //             if (data.newImagesAvailable && data.images) {
    //                 const newServerImages = data.images.map(
    //                     img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
    //                 );
    //                 // Set images and iteration together to avoid timing issues
    //                 setCurrentImages(newServerImages);
    //                 addIteration();
    //                 setCount(0);
    //             } else {
    //                 addIteration();
    //                 setCount(0);
    //             }
    //         }
    //     } catch (error) {
    //         console.error("Error sending 'no opinion':", error);
    //     }
    // };

     useEffect(() => {
        const queryParams = new URLSearchParams(window.location.search);
        const iterationParam = queryParams.get("iteration");
        const iterToUse = parseInt(iterationParam, 10) || 0;
        setCurrentIteration(iterToUse);
        
    }, []);

    const loadTaskData = async (id) => {
        try {
            const data = await getTaskData(id);
            const ratedImagesMap = {};

            let highestIteration = 0;
            Object.keys(data).forEach(iterKey => {
                const iteration = parseInt(iterKey.replace("it", ""), 10);
                if (!isNaN(iteration) && iteration > highestIteration) {
                    highestIteration = iteration;
                }
            });

            setRatedImages(ratedImagesMap);
            setCurrentIteration(highestIteration);

            const currentIterKey = `it${highestIteration}`;

            if (data[currentIterKey] && data[currentIterKey].images) {
                const serverImages = data[currentIterKey].images.map(
                    img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                );
                setCurrentImages(serverImages);
                setImagesLoaded(true);
            } else {
                try {
                    const imageData = await getInitialImages(id);
                    if (imageData.error === "" && imageData.images && imageData.images.length > 0) {
                        const serverImages = imageData.images.map(
                            img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                        );
                        setCurrentImages(serverImages);
                        setImagesLoaded(true);
                    } else {
                        const initialImages = getInitialImageForTaskId(id);
                        setCurrentImages(initialImages);
                        setImagesLoaded(true);
                    }
                } catch (error) {
                    const initialImages = getInitialImageForTaskId(id);
                    setCurrentImages(initialImages);
                    setImagesLoaded(true);
                }
            }
        } catch (error) {
            showMessage("Error", `Fehler beim Laden der Bewertungen für Benutzer ${id}: ${error.message}`, "error");
        }
    };

    const loadSpecificTaskIteration = async (taskId, iterationNum) => {
        try {
            const imageData = await getTaskImages(taskId, iterationNum);

            if (imageData.error) {
                throw new Error(imageData.error);
            }

            setCurrentIteration(iterationNum);

            if (imageData.images && imageData.images.length > 0) {
                // Bilder mit einer kleinen Verzögerung laden für sanfteren Übergang
                setTimeout(() => {
                    const serverImages = imageData.images.map(
                        img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                    );
                    setCurrentImages(serverImages);
                    setImagesLoaded(true);
                }, 200); // Kurze Verzögerung für besseren visuellen Übergang

                // Jetzt laden wir die Bewertungsdaten für diese Iteration
                const data = await getTaskData(taskId);

                const iterationKey = `it${iterationNum}`;
                if (data[iterationKey]) {
                    // Aktualisiere die bereits bewerteten Bilder
                    const ratedImagesMap = { ...ratedImages };
                    if (data[iterationKey].index) {
                        data[iterationKey].index.forEach((imageIndex) => {
                            const key = `${iterationNum}_${imageIndex}`;
                            ratedImagesMap[key] = true;
                        });
                    }
                    setRatedImages(ratedImagesMap);
                }
            }
        } catch (error) {
            console.error(`Fehler beim Laden der Iteration ${iterationNum}:`, error);
        }
    };


    /** 
     * Initalize the iterration and reset it if needed. 
     */
    const resetIteration = async () => {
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
            setRatedImages({});
            // setTaskDataInitialized(true);
            setCurrentIteration(0);
            setCount(0);
            setCurrentImageIndex(0);
            setHasRated(false);
            setNewRating(0);

            updateUrlWithTaskAndIteration(taskId, 0);

            // Load the new images after setting states
            await loadTaskData(taskId);

            // Start timer 
            if (timer && typeof timer.start === 'function') {
                timer.start();
                console.log(`Timer started for new Task ${taskId}`);
            }

            // Removed page reload - this was causing image jumping
        } catch (error) {
            showMessage("Error", `There was an error creating a new task (current taskId: ${taskId}). Please try again. Error Message: ${error}`, "error");
        }
    }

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
        onSatisfyChange(true);
    };

    /***
     * Effect to handle changes in taskId which means we need to reset the current images and index.
     * And thus, starte a new iterrarion over the new images.
     */
    useEffect(() => {
        if (taskId) {
            console.log("[IterateController] taskId changed:", taskId);
            resetIteration();
        }
    }, [taskId]);

    return (
        <div id="iterateController">
            <ImageDisplay
                currentImages={currentImages}
                currentImageIndex={currentImageIndex}
            />
             <RatingInput
                setNewRating={setNewRating}
                onSubmitRating={handleAddRating}
                // onCreateNewTask={handleNewTask}
                onSatisfyChange={handleSatisfyChange}
                textTaskStatement={textTaskStatement}
            />
        </div>
    );
}