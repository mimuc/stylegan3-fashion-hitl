import React, { useState, useEffect, useRef } from 'react';
import { getInitialImageForTaskId, getCompletedPath } from './utils';
import ImageDisplay from './ImageDisplay';
import RatingInput from './RatingInput';
import { useFooter } from "../FooterContext";
import { submitRating, getTaskData, getInitialImages, getTaskImages, markSatisfied, skipTask } from './api';
import { useNavigate } from 'react-router-dom';
import { Box } from '@mui/material';
import { CONFIG } from '../../config';
import { generatorError } from '../../locales/en';

import { useSetTaskAndIteration } from '../../hooks/useSetTaskAndIteration';


export default function IterateController({ uuid, taskId, timer, saveTaskDuration, onSatisfyChange, textTaskStatement, tutorial, free, standalone, textSaved, isTransition: parentIsTransition, setIsTransition: setParentIsTransition }) {
    const navigate = useNavigate();
    const setTaskAndIteration = useSetTaskAndIteration();
    const { showMessage: originalShowMessage } = useFooter();

    const [currentImageIndex, setCurrentImageIndex] = useState(0);
    const [countImagesShown, setCountImagesShown] = useState(0);
    const [latestRating, setLatestRating] = useState(-1);
    const [ratedImages, setRatedImages] = useState({});

    const [currentIteration, setCurrentIteration] = useState(0);
    const [currentImages, setCurrentImages] = useState([]);
    const [imagesLoaded, setImagesLoaded] = useState(false);
    const [gaveFeedback, setGaveFeedback] = useState(false);
    const [isTransition, setIsTransition] = useState(false);
    const [isSatisfied, setIsSatisfied] = useState(false);  // Track if user clicked "I am satisfied"



    console.log('[ImageDisplay] Props received:', { currentImages, currentImageIndex });

    //no footer when tutorial prop is true
    const showMessage = tutorial
        ? () => { }
        : originalShowMessage;

    // Sync local isTransition state with parent component
    useEffect(() => {
        if (setParentIsTransition) {
            setParentIsTransition(isTransition);
        }
    }, [isTransition, setParentIsTransition]);

    const addIteration = () => {
        setCurrentIteration(prev => {
            const next = prev + 1;
            console.log(next)
            return next;
        });
    };

    const addIndex = () => {
        setCurrentImageIndex(prev => {
            const next = prev + 1;
            return next;
        });
    };

    const resetIndex = () => {
        setCurrentImageIndex(prev => {
            const next = 0;
            return next;
        });
    };

    // Separate useEffect to handle URL updates when state changes
    useEffect(() => {
        if (taskId !== undefined && currentIteration !== undefined && currentImageIndex !== undefined) {
            setTaskAndIteration(taskId, currentIteration, currentImageIndex);
        }
    }, [taskId, currentIteration, currentImageIndex]);


    const sliderObjectRef = useRef();

    // Track decision time: when an image becomes visible until it is rated
    const shownAtRef = useRef(null);
    const [lastImageReady, setLastImageReady] = useState(null);

    const handleImageReady = () => {
        // Signal that current image is ready and immediately start timer
        const timestamp = Date.now();
        setLastImageReady(`${currentImageIndex}_${timestamp}`);

        // Start timer immediately when image is ready
        shownAtRef.current = performance.now();
        console.log(`Decision timer started for image ${currentImageIndex} at load`);
    };

    useEffect(() => {
        // This effect mainly serves as a backup and for logging
        if (lastImageReady && currentImages && currentImages.length > 0) {
            console.log(`Image context confirmed for image ${currentImageIndex}`);
        }
    }, [currentImages, currentImageIndex, lastImageReady]);


    /**
     * Handles the submission of the rating for the current image.
     * @returns {Promise<void>}
     */
    const handleSubmitRating = async () => {
        const imageKey = `${currentIteration}_${currentImageIndex}`;
        const ratingValue = latestRating;
        setRatedImages(prev => ({ ...prev, [imageKey]: true }));
        const isUpdatingRating = ratedImages[imageKey];
        setGaveFeedback(true);

        try {
            const decisionTimeMs = performance.now() - (shownAtRef.current || performance.now());

            const tempRatingData = {
                uuid: uuid,
                rating: ratingValue,
                imageIndex: currentImageIndex,
                iteration: currentIteration,
                taskId: taskId,
                isUpdate: isUpdatingRating,
                decision_time_ms: decisionTimeMs,
            };
            console.log("[handleSubmitRating]", tempRatingData);
            if (currentImageIndex === CONFIG.IMAGES_PER_ITERATION - 1) {
                setIsTransition(true);
            }

            const data = await submitRating(tempRatingData);
            console.log("[handleSubmitRating]", data);

            if (data.navigateToHighest && data.highestIteration !== undefined) {
                setIsTransition(false);
                setGaveFeedback(false);
                setTimeout(() => {
                    loadSpecificTaskIteration(taskId, data.highestIteration);
                }, 500);
                return;
            }

            if (!isUpdatingRating) {
                const newCount = countImagesShown + 1;
                setCountImagesShown(newCount);
            }

            const MAX_ITERATIONS = 14;

            if (currentIteration >= MAX_ITERATIONS) {
                showMessage("Info", `Maximum iterations (${MAX_ITERATIONS}) reached.${standalone ? '' : ' Moving to next task.'}`, "info");

                // Capture task duration before skipping
                let taskDuration = null;
                if (timer && typeof timer.stop === 'function') {
                    taskDuration = timer.stop() * 1000; // Convert to milliseconds
                    console.log(`Task duration: ${taskDuration}ms for max iteration skip of Task ${taskId}`);
                }

                try {
                    // Use skip functionality instead of satisfaction
                    alert(`You have reached the maximum number of iterations for this task.${standalone ? '' : ' The system will now move you to the next task.'}`);
                    await skipTask(uuid, taskId, taskDuration);
                    console.log(`Task ${taskId} marked as discontinued due to max iterations`);
                } catch (error) {
                    console.error('Error skipping task at max iterations:', error);
                }

                // Special handling for task 10 (free mode) - navigate to completed
                if (taskId === 10) {
                    navigate(getCompletedPath());
                    return;
                }

                // Trigger task progression for other tasks
                onSatisfyChange(true);
                return;
            }

            if (currentImageIndex === CONFIG.IMAGES_PER_ITERATION - 1) {

                // Check if user is satisfied - if so, don't generate new images
                if (isSatisfied) {
                    console.log('[IterateController] User is satisfied, stopping optimization');
                    setIsTransition(false);
                    return;
                }

                console.log('[IterateController] Setting iteration loading to true');
                setIsTransition(true);
                console.log('[IterateController] isTransition set to TRUE');

                if (data.newImagesAvailable && data.images) {
                    const serverImages = data.images.map(
                        img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${uuid}/${img}`
                    );

                    console.log('[IterateController] Starting new iteration timeout');

                    setTimeout(() => {
                        console.log('[IterateController] Setting new images and clearing loading state');


                        const newIteration = currentIteration + 1;
                        setCurrentIteration(newIteration);
                        setCurrentImageIndex(0);
                        setCurrentImages(serverImages);
                        setCountImagesShown(0);
                        setIsTransition(false);
                        setGaveFeedback(false);
                        sliderObjectRef.current?.resetSliderPositionToDefault();

                        // URL will be updated by useEffect when newIteration state changes
                    }, 1500);

                } else {
                    // Ensure transition state is cleared even on error
                    setIsTransition(false);
                    if (data.status === "error") {
                        // Submitting the rating again tries to generate the images again
                        alert(generatorError);
                        return;
                    }
                    showMessage("Error", "No new images available for the next iteration but required. Click the skip button if this error appears.", "error");

                }
            } else {

                // setCurrentImageIndex(currentImages);
                setGaveFeedback(false);
                setIsTransition(false); //not false four 4
                addIndex();
                sliderObjectRef.current?.resetSliderPositionToDefault();
            }
        } catch (error) {
            // Ensure transition state is cleared on any error
            setIsTransition(false);
            showMessage("Error", `Error sending rating: ${error.message}. Click the skip button if this error appears.`, "error");
        }
        //setTaskAndIteration(taskId, currentIteration, currentImageIndex);
    };


    useEffect(() => {
        const queryParams = new URLSearchParams(window.location.search);
        const iterationParam = queryParams.get("iteration");
        const iterToUse = parseInt(iterationParam, 10) || 0;
        showMessage("Status", `taskId:${taskId}, iterration:${iterToUse}`)
        setCurrentIteration(iterToUse);

    }, []);

    const loadTaskData = async (uuid, id) => {
        try {
            const data = await getTaskData(uuid, id);
            console.log("[loadTaskData]", data);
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
                    img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${uuid}/${img}`
                );
                setCurrentImages(serverImages);
                setImagesLoaded(true);
            } else {
                try {
                    const imageData = await getInitialImages(uuid, id);
                    if (imageData.status === "error") {
                        alert(generatorError);
                    } else if (imageData.images && imageData.images.length > 0) {
                        const serverImages = imageData.images.map(
                            img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${uuid}/${img}`
                        );
                        setCurrentImages(serverImages);
                        setImagesLoaded(true);
                    } else {
                        const initialImages = getInitialImageForTaskId(uuid, id);
                        setCurrentImages(initialImages);
                        setImagesLoaded(true);
                    }
                } catch (error) {
                    const initialImages = getInitialImageForTaskId(uuid, id);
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
            const imageData = await getTaskImages(uuid, taskId, iterationNum);

            if (imageData.error) {
                throw new Error(imageData.error);
            }

            setCurrentIteration(iterationNum);

            if (imageData.images && imageData.images.length > 0) {
                // short time ut for ease transition
                setTimeout(() => {
                    const serverImages = imageData.images.map(
                        img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${uuid}/${img}`
                    );
                    setCurrentImages(serverImages);
                    setImagesLoaded(true);
                }, 200);

                // Load data for task
                const data = await getTaskData(uuid, taskId);

                const iterationKey = `it${iterationNum}`;
                if (data[iterationKey]) {
                    // Update rated images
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
    const resetIteration = async (uuid) => {
        setCurrentImages([]);
        resetIndex();

        let duration = 0;
        if (timer && typeof timer.stop === 'function') {
            duration = timer.stop();
            console.log(`Timer stopped after ${duration} seconds for Task ${taskId}`);

            try {
                await saveTaskDuration(uuid, taskId, duration);
                console.log(`Timer duration (${duration}s) for Task ${taskId} successfully saved`);
            } catch (error) {
                console.error("Error saving timer duration:", error);
            }
        }


        setRatedImages({});
        // setTaskDataInitialized(true);
        setCurrentIteration(0);
        setCountImagesShown(0);
        resetIndex();
        setIsTransition(false);
        setGaveFeedback(false);
        setIsSatisfied(false);  // Reset satisfied state for new task
        sliderObjectRef.current?.resetSliderPositionToDefault();

        // URL will be updated by useEffect when states change

        // Load the new images after setting states
        await loadTaskData(uuid, taskId);

        // Start timer 
        if (timer && typeof timer.start === 'function') {
            timer.start();
            console.log(`Timer started for new Task ${taskId}`);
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



        setIsSatisfied(true);


        let taskDuration = 0;
        if (timer && typeof timer.stop === 'function') {
            taskDuration = timer.stop() * 1000; // Convert to milliseconds
            console.log(`Task duration: ${taskDuration}ms for Task ${taskId}`);
        }


        const decisionTimeMs = performance.now() - (shownAtRef.current || performance.now());
        console.log(`Decision time: ${decisionTimeMs}ms for satisfaction`);

        try {
            await markSatisfied({
                uuid,
                taskId,
                iteration: currentIteration,
                imageIndex: currentImageIndex,
                duration: taskDuration,
                decisionTime: decisionTimeMs
            });
            console.log(`Satisfaction marked with duration: ${taskDuration}ms, decisionTime: ${decisionTimeMs}ms`);
        } catch (e) {
            console.warn('Failed to mark satisfied on server:', e);
        }

        if (taskId === 9) {
            const currentUuid = new URLSearchParams(window.location.search).get('uuid');
            navigate(`/study/free?uuid=${currentUuid}&taskid=10&iteration=0`);
            return;
        }
        onSatisfyChange(true);
    };


    /***
     * Effect to handle changes in taskId which means we need to reset the current images and index.
     * And thus, starte a new iterrarion over the new images.
     */
    useEffect(() => {
        if (taskId > -1 && uuid) {
            console.log(`[IterateController] uuid: ${uuid}, taskId changed: ${taskId}`);
            resetIteration(uuid);
        }
    }, [uuid, taskId]);

    return (
        <Box sx={{
            width: { xs: '90vw', sm: '20rem', md: '28rem', lg: '35rem' },
            maxWidth: '500px',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center'
        }}>
            <ImageDisplay
                currentImages={currentImages}
                currentImageIndex={currentImageIndex}
                isTransition={isTransition}
                onImageReady={handleImageReady}
                currentIteration={currentIteration}
                tutorial={tutorial}
            />
            <RatingInput
                ref={sliderObjectRef}
                setLatestRating={setLatestRating}
                onSubmitRating={handleSubmitRating}
                onSatisfyChange={handleSatisfyChange}
                tutorial={tutorial}
                free={free}
                currentIteration={currentIteration}
                textTaskStatement={textTaskStatement}
                isTransition={isTransition}
                textSaved={textSaved}
                uuid={uuid}
            />
        </Box>
    );
}