import { useState, useEffect } from 'react';
import { getTaskData, getInitialImages, getTaskImages } from './api';
import { getInitialImageForTaskId, updateUrlWithTaskAndIteration } from './utils';

export default function useTaskData() {
    const [taskId, setTaskId] = useState(1);
    const [currentIteration, setCurrentIteration] = useState(0);
    const [currentImages, setCurrentImages] = useState([]);
    const [ratedImages, setRatedImages] = useState({});
    const [imagesLoaded, setImagesLoaded] = useState(false);
    const [taskDataInitialized, setTaskDataInitialized] = useState(false);

    useEffect(() => {
        const queryParams = new URLSearchParams(window.location.search);
        const taskIdParam = queryParams.get("taskid");
        const iterationParam = queryParams.get("iteration");
        const isTaskIdSet = taskIdParam !== null && taskIdParam.trim() !== "";

        const savedTaskId = localStorage.getItem('currentTaskId');
        let idToUse;

        if (isTaskIdSet) {
            idToUse = parseInt(taskIdParam, 10);
            localStorage.setItem('currentTaskId', idToUse.toString());
            setTaskId(idToUse);
            setTaskDataInitialized(true);
            loadTaskData(idToUse);

            if (iterationParam !== null && iterationParam.trim() !== "") {
                const iterToLoad = parseInt(iterationParam, 10);
                setTimeout(() => {
                    loadSpecificTaskIteration(idToUse, iterToLoad);
                }, 500);
            }
        } else if (savedTaskId) {
            idToUse = parseInt(savedTaskId, 10);
            setTaskId(idToUse);
            setTaskDataInitialized(true);
            loadTaskData(idToUse);
        }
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
            console.error(`Fehler beim Laden der Bewertungen für Benutzer ${id}:`, error);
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

    return {
        taskId,
        setTaskId,
        currentIteration,
        setCurrentIteration,
        currentImages,
        setCurrentImages,
        ratedImages,
        setRatedImages,
        imagesLoaded,
        setImagesLoaded,
        taskDataInitialized,
        setTaskDataInitialized,
        loadTaskData,
        loadSpecificTaskIteration
    };
}