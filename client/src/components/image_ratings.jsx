import React, { useState, useEffect } from 'react';
import DiscreteSlider from './discreteslider';
import { Button, IconButton, Dialog, DialogActions, DialogContent, DialogContentText, DialogTitle } from '@mui/material';
import PersonAddIcon from '@mui/icons-material/PersonAdd';
import DeleteIcon from '@mui/icons-material/Delete';
import CheckroomIcon from '@mui/icons-material/Checkroom'

export default function ImageRatingComponent() {

    const placeholderImage = ["images/original.png"];

    const [currentIteration, setCurrentIteration] = useState(0);
    const [currentImageIndex, setCurrentImageIndex] = useState(0);
    const [newRating, setNewRating] = useState(0);
    const [count, setCount] = useState(0);
    const [hasRated, setHasRated] = useState(false);
    const [openAlert, setOpenAlert] = useState(false);
    const [alertMessage, setAlertMessage] = useState("");
    const [alertTitle, setAlertTitle] = useState("");
    const [currentImages, setCurrentImages] = useState(placeholderImage);
    const [imagesLoaded, setImagesLoaded] = useState(false);
    const [taskId, settaskId] = useState(1);
    const [ratedImages, setRatedImages] = useState({});
    const [taskDataInitialized, settaskDataInitialized] = useState(false);
    const [isResetting, setIsResetting] = useState(false);
    const [showPreview, setShowPreview] = useState(false);
    const [previewTimer, setPreviewTimer] = useState(null);
    const [showInitialImage, setShowInitialImage] = useState(true);
    const [isExperimentComplete, setIsExperimentComplete] = useState(false);
    const intervalRef = useRef(null);

    useEffect(() => {
        // Currently resetting, do nothing
        if (isResetting) {
            return;
        }

        //  query params
        const queryParams = new URLSearchParams(window.location.search);
        const taskIdParam = queryParams.get("taskid");
        const iterationParam = queryParams.get("iteration");
        const istaskIdSet = taskIdParam !== null && taskIdParam.trim() !== "";

        console.log(`URL Parameter geladen: taskid=${taskIdParam}, iteration=${iterationParam}`);

        // task-ID  from local storage?
        const savedtaskId = localStorage.getItem('currenttaskId');

        // initialize taskId 
        let idToUse;

        if (istaskIdSet) {
            // Use taskID from Url
            idToUse = parseInt(taskIdParam, 10);
            console.log(`Verwende task-ID ${idToUse} aus der URL`);
            // save for later
            localStorage.setItem('currenttaskId', idToUse.toString());
            settaskId(idToUse);
            settaskDataInitialized(true);

            // Load data of current task
            loadtaskData(idToUse);

            // if iteration in url load it
            if (iterationParam !== null && iterationParam.trim() !== "") {
                const iterToLoad = parseInt(iterationParam, 10);
                console.log(`Lade spezifische Iteration ${iterToLoad} aus URL-Parameter`);
                // little delay so task data will be loaded before
                setTimeout(() => {
                    loadSpecifictaskIteration(idToUse, iterToLoad);
                }, 500);
            }
        } else if (savedtaskId) {
            // Usae saved TaskID
            idToUse = parseInt(savedtaskId, 10);
            console.log(`Keine URL-Parameter gefunden, verwende gespeicherte task-ID ${idToUse}`);
            settaskId(idToUse);
            settaskDataInitialized(true);
            loadtaskData(idToUse);
        } else {
            // KNo task ID use new taskID
            console.log("Keine task-ID gefunden, erstelle neuen task");
            createNewtaskFile();
        }
    }, [isResetting]);

    const Timer = (() => {
        let duration = 0;
        let timerActive = false;
        let intervalId = null;

        const start = () => {
            if (timerActive) return;
            timerActive = true;
            intervalId = setInterval(() => {
                duration++;
                console.log("Duration:", duration, "Sekunden");
            }, 1000);
            console.log("Timer gestartet");
        };

        const stop = () => {
            if (!timerActive) return;
            clearInterval(intervalId);
            timerActive = false;
            console.log("Timer gestoppt bei", duration, "Sekunden");
        };

        const reset = () => {
            duration = 0;
            console.log("Timer zurückgesetzt");
        };

        const getDuration = () => duration;

        return { start, stop, reset, getDuration };
    })();

    // Beispiel:

    Timer.start();

    setTimeout(() => {
        Timer.stop();
        console.log("Gemessene Dauer:", Timer.getDuration(), "Sekunden");
    }, 5000);


    const navigateToHighestIteration = (highestIteration) => {
        console.log(`Navigiere zur höchsten Iteration ${highestIteration}`);
        const currentUrl = new URL(window.location.href);
        currentUrl.searchParams.set("iteration", highestIteration.toString());
        window.history.replaceState({}, '', currentUrl.toString());
        loadSpecifictaskIteration(taskId, highestIteration);
    };

    // --- Marker Sending Function (Identical logic to before) ---
    const sendLSLMarker = async (marker) => {
        try {
            await fetch('https://genfashioneeg.medien.ifi.lmu.de/api/ratings/marker', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ marker: marker }),
            });
            console.log(`Marker sent: ${marker}`);
        } catch (error) {
            console.error('Error connecting to marker server:', error);
        }
    };
    // define loadtaskData-function
    const loadtaskData = (id) => {
        console.log(`Lade Bewertungsdaten für task ${id}...`);

        // initialize eine Map für rated images
        const ratedImagesMap = {};

        fetch(`https://genfashioneeg.medien.ifi.lmu.de/api/ratings/${id}`)
            .then(response => response.json())
            .then(data => {
                //find highest iteration
                let highestIteration = 0;
                Object.keys(data).forEach(iterKey => {
                    // in number with base 10
                    const iteration = parseInt(iterKey.replace("it", ""), 10);
                    //correct and current higher than highest?
                    if (!isNaN(iteration) && iteration > highestIteration) {
                        // add
                        highestIteration = iteration;
                    }
                });

                // Map all images in rated images
                setRatedImages(ratedImagesMap);
                //sat it on highet found
                setCurrentIteration(highestIteration);

                // key for the highest iteration
                const currentIterKey = `it${highestIteration}`;

                // Always use generated images, even if iteration is 0
                if (data[currentIterKey] && data[currentIterKey].images) {
                    // Server-URL 
                    const serverImages = data[currentIterKey].images.map(
                        // URLS point directly to image resources on the server
                        img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                    );
                    // Updating with server paths
                    console.log("Bild-URLs:", serverImages);
                    setCurrentImages(serverImages);
                    setImagesLoaded(true);
                } else {
                    // keine Bilder für die aktuelle Iteration vorhanden sind, nimm generierte
                    console.log("Keine Bilder für die aktuelle Iteration gefunden, fordere neue an...");

                    // Zuerst versuchen, vom Server generierte Bilder zu laden
                    fetch(`https://genfashioneeg.medien.ifi.lmu.de/api/get_initial_images/${id}`)
                        .then(response => response.json())
                        .then(imageData => {
                            console.log("Response von get_initial_images:", imageData);
                            if (imageData.error === "" && imageData.images && imageData.images.length > 0) {
                                const serverImages = imageData.images.map(
                                    img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                                );
                                console.log(`Bilder vom Server geladen für task ${id}:`, serverImages);
                                setCurrentImages(serverImages);
                                setImagesLoaded(true);
                            } else {
                                // Wenn keine Bilder vom Server verfügbar sind, versuche nutzerspezifische Initialbilder
                                console.log(`Keine Bilder vom Server verfügbar für task ${id}, verwende nutzerspezifische Initialbilder`);
                                const initialImages = getInitialImageFortaskId(id);
                                setCurrentImages(initialImages);
                                setImagesLoaded(true);
                                console.log(`Verwende initialBilder für task ${id}:`, initialImages);
                            }
                        })
                        .catch(error => {
                            console.error("Fehler beim Laden der generierten Bilder:", error);
                            // Bei Fehler ebenfalls auf Initialbilder zurückfallen
                            const initialImages = getInitialImageFortaskId(id);
                            setCurrentImages(initialImages);
                            setImagesLoaded(true);
                            console.log(`Nach Fehler: Verwende initialBilder für task ${id}:`, initialImages);
                        });
                }
            })
            .catch(error => console.error(`Fehler beim Laden der Bewertungen für Benutzer ${id}:`, error));
    };

    // Lädt task daten automatisch neu wenn sich die Ähngen taskId oder taskDataInitialized ändern
    // Wichtig z.B. bei Reset, Aktuelle Daten neu gerendert werden oder New task angelegt wird
    useEffect(() => {
        if (taskDataInitialized && taskId) {
            loadtaskData(taskId);
        }
    }, [taskId, taskDataInitialized]);

    // Starte den erstes 3 sek bild, wenn die Bilder geladen wurden
    useEffect(() => {
        if (imagesLoaded && currentImages.length > 0 && !showPreview) {
            console.log("Starte ersten 3-sec-eeg-Zyklus...");
            setTimeout(() => {
                startImage3sec();
            }, 1000);
        }

    }, [imagesLoaded, currentImages.length]);

    // Auto-Bildwechsel mit 3-Sekunden-eeg-zykulus
    // Starte den Prozess mit 3-Sekunden-eeg-zyklus → dann Rating
    useEffect(() => {
        if (imagesLoaded && currentImages.length > 0) {
            startImage3sec();
        }

    }, [imagesLoaded, currentImages, currentImageIndex]);

    // 3 sek Bild
    const startImage3sec = () => {

        setShowPreview(true);
        //  Timer für 3 Sekunden
        clearTimeout(previewTimer);
        const timer = setTimeout(() => {
            // Nach 3 Sekunden Rating-Interface zeigen
            setShowPreview(false);
        }, 3000);

        setPreviewTimer(timer);
    };
    // setzte ratings zurück
    const resetRating = () => {
        setNewRating(0);
        setHasRated(false);
    };

    const nextImage = () => {
        //Falls noch nicht bewertet
        if (!hasRated) {
            // für identifikation wieder
            const imageKey = `${currentIteration}_${currentImageIndex}`;
            if (ratedImages[imageKey]) {
                // Bild bereits bewertet -> zum nächsten Bild, % um in den Grenzen zu bleiben
                setCurrentImageIndex((prevIndex) => (prevIndex + 1) % currentImages.length);
                setNewRating(0);
                setHasRated(false);
            } else {
                // Zeige Warnung
                //setAlertTitle("Please rate the picture first");
                //setAlertMessage("You must first submit a rating or select \"No Opinion\" before you can switch to the next image.");
                //setOpenAlert(true);
            }
            return;
        }

        setCurrentImageIndex((prevIndex) => (prevIndex + 1) % currentImages.length);
        setNewRating(0);
        setHasRated(false);
    };



    //currently not needed
    const prevImage = () => {
        if (!hasRated) {
            // Prüfen, ob das aktuelle Bild bereits in einer früheren Sitzung bewertet wurde
            const imageKey = `${currentIteration}_${currentImageIndex}`;
            if (ratedImages[imageKey]) {
                // Bild wurde bereits bewertet, erlaube Navigation
                setCurrentImageIndex((prevIndex) =>
                    prevIndex === 0 ? currentImages.length - 1 : prevIndex - 1
                );
                setNewRating(0);
                setHasRated(false);
            } else {
                // Bild wurde noch nicht bewertet, zeige Warnung
                //setAlertTitle("Please rate the picture first");
                //setAlertMessage("You must first submit a rating or select \"No Opinion\" before you can switch to the previous image    .");
                //setOpenAlert(true);
            }
            return;
        }

        setCurrentImageIndex((prevIndex) =>
            prevIndex === 0 ? currentImages.length - 1 : prevIndex - 1
        );
        setNewRating(0);
        setHasRated(false);
    };

    //Alert schließen
    const handleCloseAlert = () => {
        setOpenAlert(false);
    };

    // Iteration erhöhen
    const additeration = () => {
        setCurrentIteration(prevIteration => {
            const newIteration = prevIteration + 1;
            console.log(`Iteration wird erhöht von ${prevIteration} auf ${newIteration}`);

            // URL aktualisieren, um die neue Iteration zu reflektieren
            const currentUrl = new URL(window.location.href);
            currentUrl.searchParams.set("iteration", newIteration.toString());
            window.history.replaceState({}, '', currentUrl.toString());
            console.log(`URL aktualisiert mit neuer Iteration: ${currentUrl.toString()}`);

            return newIteration;
        });
    };

    // Erstellung automatisch beim Laden oder manueller Nutzerklick
    const createtaskCommon = (isManualCreation = false) => {
        // Wenn manuelle Erstellung, dann Reset-Prozess aktivieren
        if (isManualCreation) {
            //andere automatische Initialisierungen verhindern
            setIsResetting(true);
        }

        // Post-Anfrage -> Erstellen eines neuen Benutzers
        fetch("https://genfashioneeg.medien.ifi.lmu.de/api/create_task", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({})
        })
            .then(response => response.json())
            //JSON als data Objekt 
            .then(data => {
                const newtaskId = data.taskId;
                console.log("Neuer Benutzer erstellt:", data);


                // State-Updates
                localStorage.setItem('currenttaskId', newtaskId.toString());
                settaskId(newtaskId);
                setRatedImages({});
                settaskDataInitialized(true);
                setCurrentIteration(0);
                setCount(0);
                setCurrentImageIndex(0);
                setHasRated(false);
                setNewRating(0);


                // URL-Parameter aktualisieren, um die neue Task-ID und Iteration 0 zu reflektieren
                const currentUrl = new URL(window.location.href);
                currentUrl.searchParams.set("taskid", newtaskId.toString());
                currentUrl.searchParams.set("iteration", "0");
                window.history.replaceState({}, '', currentUrl.toString());
                console.log(`URL aktualisiert für neuen Task: ${currentUrl.toString()}`);
                // Sofort generierte Bilder laden

                // ##################### IMAGE GENERATION #########################################

                // Server-Anfrage für generierte Bilder senden
                fetch(`https://genfashioneeg.medien.ifi.lmu.de/api/get_initial_images/${newtaskId}`)
                    .then(response => response.json())
                    .then(data => {

                        if (data.images && data.images.length > 0) {
                            const serverImages = data.images.map(
                                img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                            );
                            setCurrentImages(serverImages);
                            setImagesLoaded(true);
                            console.log("Initiale Bilder geladen:", serverImages);
                        }
                    })
                    .catch(error => console.error("Fehler beim Laden der initialen Bilder:", error));

                // Zusätzliche Aktionen bei manueller Erstellung
                if (isManualCreation) {
                    setIsResetting(false);
                    setAlertTitle("New task Created");
                    setAlertMessage(`task ${newtaskId} was successfully created. The iteration starts again at 0.`);
                    //setOpenAlert(true);
                    // Kurze Verzögerung, damit der Alert angezeigt werden kann
                    setTimeout(() => {
                        // Hier verwendest du es mit dem gleichen Namen wie oben definiert
                        window.location.href = `${window.location.origin}${window.location.pathname}?taskid=${newtaskId}&iteration=0`;
                    }, 200);
                }
            })
            .catch(error => {
                if (isManualCreation) {
                    setAlertTitle("Error");
                    setAlertMessage("There was an error creating a new task. Please try again.");
                    setOpenAlert(true);
                    setIsResetting(false);
                }
            });


    };

    // Automatische Erstellung beim ersten Laden
    const createNewtaskFile = () => {
        createtaskCommon(false);
    };

    // Manuelle Erstellung durch Benutzerinteraktion
    const handleNewtask = () => {
        createtaskCommon(true);




    };


    const handleAddRating = () => {
        // Bild bereits bewertet ? Erstelle Schlüssel für das aktuelle Bild,
        // aus der Iteration und dem Bildindex
        const imageKey = `${currentIteration}_${currentImageIndex}`;

        const ratingValue = newRating === 0 ? 0 : newRating;


        // Bild als bewertet markieren
        setRatedImages(prev => ({ ...prev, [imageKey]: true }));

        // Prüfen, ob das Bild bereits bewertet wurde
        const isUpdatingRating = ratedImages[imageKey];

        console.log(`${isUpdatingRating ? 'Überschreibe' : 'Sende neue'} Bewertung ${newRating} für Bild ${currentImageIndex} in Iteration ${currentIteration}`);

        fetch("https://genfashioneeg.medien.ifi.lmu.de/api/ratings", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                rating: ratingValue,
                imageIndex: currentImageIndex,
                iteration: currentIteration, // Stellen wir sicher, dass dies die richtige Iteration ist
                taskId: taskId,
                isUpdate: isUpdatingRating,
                forceIteration: currentIteration // Parameter, der das Backend anweist, die aktuelle Iteration zu verwenden
            }),
        })
            .then(response => response.json())
            .then(data => {
                console.log("Rating submitted successfully:", data);

                // Bild als bewertet markieren
                setRatedImages(prev => ({ ...prev, [imageKey]: true }));

                // Prüfe, ob wir zu einer höheren Iteration navigieren müssen
                if (data.navigateToHighest && data.highestIteration !== undefined) {
                    console.log(`Server verlangt Navigation zur höchsten Iteration ${data.highestIteration}`);
                    // Nach kurzer Verzögerung zur höchsten Iteration navigieren
                    setTimeout(() => {
                        navigateToHighestIteration(data.highestIteration);
                    }, 500);
                    return; // Weitere Verarbeitung stoppen, da wir zur höchsten Iteration navigieren
                }

                // Nur wenn es keine Aktualisierung einer bestehenden Bewertung war, inkrementiere den Zähler
                if (!isUpdatingRating) {
                    const newCount = count + 1;
                    setCount(newCount);
                    console.log(`Erhöhe Bewertungszähler auf ${newCount}/4 in Iteration ${currentIteration}`);
                }

                setHasRated(true);

                // Nach 4 Bewertungen zur nächsten Iteration
                if (count === 3) {
                    // Verarbeite neue Bilder für die neue Iteration BEVOR wir die Iteration erhöhen
                    if (data.newImagesAvailable && data.images) {
                        const serverImages = data.images.map(
                            img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                        );

                        // WICHTIG: Erst die Bilder setzen
                        setCurrentImages(serverImages);
                        console.log("Neue Bilder geladen:", serverImages);

                        // Dann mit setTimeout die Iteration erhöhen und zum ersten Bild gehen
                        setTimeout(() => {
                            additeration();
                            setCount(0);
                            setCurrentImageIndex(0);
                            setNewRating(0);
                            setHasRated(false);

                            // Starte den 3-Sekunden-Zyklus für das erste Bild der neuen Iteration
                            setTimeout(() => {
                                startImage3sec();
                            }, 300);
                        }, 100);
                    } else {
                        // Keine neuen Bilder verfügbar, trotzdem Iteration erhöhen
                        additeration();
                        setCount(0);

                        // Zum nächsten Bild gehen und den Vorschau-Zyklus starten
                        const nextIndex = (currentImageIndex + 1) % currentImages.length;
                        setCurrentImageIndex(nextIndex);
                        setNewRating(0);
                        setHasRated(false);

                        // Nach kurzer Verzögerung den 3-sec-Zyklus starten
                        setTimeout(() => {
                            startImage3sec();
                        }, 500);
                    }
                } else {
                    // Normaler Fall (nicht die letzte Bewertung)
                    // Zum nächsten Bild gehen und den Vorschau-Zyklus starten
                    const nextIndex = (currentImageIndex + 1) % currentImages.length;
                    setCurrentImageIndex(nextIndex);
                    setNewRating(0);
                    setHasRated(false);

                    // Nach kurzer Verzögerung den 3-sec-Zyklus starten
                    setTimeout(() => {
                        startImage3sec();
                    }, 500);
                }
            })
            .catch(error => console.error("Error sending data:", error));
    };

    const handleNoOpinion = () => {
        // schlüssel für aktuelles Bild sowie in add rating
        const imageKey = `${currentIteration}_${currentImageIndex}`;
        if (ratedImages[imageKey]) {
            // Bei bereits bewertetem Bild direkt zum nächsten wechseln
            console.log("Bild wurde bereits bewertet, gehe zum nächsten Bild");
            setCurrentImageIndex((prevIndex) => (prevIndex + 1) % currentImages.length);
            setNewRating(0);
            return;
        }

        // Verhindern zusätzlicher Bewertungen
        setRatedImages(prev => ({ ...prev, [imageKey]: true }));

        // Prüfen, ob das Bild bereits bewertet wurde
        const isUpdatingRating = ratedImages[imageKey];

        console.log(`${isUpdatingRating ? 'Überschreibe mit' : 'Sende neue'} "Keine Meinung" für Bild ${currentImageIndex} in Iteration ${currentIteration}`);

        fetch("https://genfashioneeg.medien.ifi.lmu.de/api/ratings", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                rating: "NaN",
                imageIndex: currentImageIndex,
                iteration: currentIteration,
                taskId: taskId,
                isUpdate: isUpdatingRating,
                forceIteration: currentIteration // Parameter, der das Backend anweist, die angegebene Iteration zu verwenden
            }),
        })
            .then(response => response.json())
            .then(data => {
                console.log("No Opinion submitted successfully:", data);
                // Bild als bewertet markieren, sichterstellen das richtig im state 
                setRatedImages(prev => ({ ...prev, [imageKey]: true }));

                // Prüfe, ob wir zu einer höheren Iteration navigieren müssen
                if (data.navigateToHighest && data.highestIteration !== undefined) {
                    console.log(`Server verlangt Navigation zur höchsten Iteration ${data.highestIteration}`);
                    // Nach kurzer Verzögerung zur höchsten Iteration navigieren
                    setTimeout(() => {
                        navigateToHighestIteration(data.highestIteration);
                    }, 500);
                    return; // Weitere Verarbeitung stoppen, da wir zur höchsten Iteration navigieren
                }

                // Nur wenn es keine Aktualisierung einer bestehenden Bewertung war, inkrementiere den Zähler
                if (!isUpdatingRating) {
                    const newCount = count + 1;
                    setCount(newCount);
                    console.log(`Erhöhe Bewertungszähler auf ${newCount}/4 in Iteration ${currentIteration}`);
                }

                // Benutzer hat Bild bewertet, state ist für navigation
                setHasRated(true);

                // Nächstes Bild gehen & den eeg3-sec-Zyklus starten
                const nextIndex = (currentImageIndex + 1) % currentImages.length;
                setCurrentImageIndex(nextIndex);
                setNewRating(0);
                setHasRated(false);

                // Nach kurzer Verzögerung automatisch die eeg3-sec-Zyklus für das nächste Bild starten
                setTimeout(() => {
                    startImage3sec();
                }, 500);

                // Nach 4 Bewertungen zur nächsten Iteration 
                if (count === 3) {
                    additeration();
                    // setzte count zurück
                    setCount(0);

                    //Neue It, lade neuen Bildern
                    if (data.newImagesAvailable && data.images) {
                        const newServerImages = data.images.map(
                            img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                        );
                        setCurrentImages(newServerImages);
                    }
                }
            })
            .catch(error => console.error("Error sending data:", error));
    };

    const resettaskID = () => {

        setAlertTitle("Reset task IDs");
        setAlertMessage("All task data will be deleted! This action cannot be undone. Do you want to proceed?");

        const executeReset = () => {

            setIsResetting(true);
            setRatedImages({});
            setCurrentIteration(0);
            setCount(0);
            setCurrentImageIndex(0);
            setHasRated(false);
            setNewRating(0);
            const currentUrl = new URL(window.location.href);
            currentUrl.search = '';
            currentUrl.searchParams.set("taskid", "1");
            currentUrl.searchParams.set("iteration", "0");
            window.history.replaceState({}, '', currentUrl.toString());

            //############################## NO IMAGE GENERATION ANYMORE ####################

            // API-Aufruf zum Löschen von allen Dateien
            fetch("https://genfashioneeg.medien.ifi.lmu.de/api/delete_all_taskIDs", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({})
            })
                .then(response => {
                    if (!response.ok) {
                        throw new Error(`HTTP error! Status: ${response.status}`);
                    }
                    return response.json();
                })
                .then(data => {
                    console.log("Alle Task-Daten gelöscht:", data);

                    // Erstelle neuen Task
                    return fetch("https://genfashioneeg.medien.ifi.lmu.de/api/create_task", {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json",
                        },
                        body: JSON.stringify({})
                    });
                })
                .then(response => response.json())
                .then(taskData => {
                    // Bestätigungsmeldung
                    setAlertTitle("Confirmation");
                    setAlertMessage(`New task with ID ${taskData.taskId} has been created. The page will reload now.`);
                    setOpenAlert(true);

                    // task-ID in localStorage speichern
                    localStorage.setItem('currenttaskId', taskData.taskId.toString());


                    setTimeout(() => {
                        //Seiten reload
                        window.location.href = `${window.location.origin}${window.location.pathname}?taskid=${taskData.taskId}&iteration=0`;
                    }, 2000); // 2 Sekunden warten
                })
                .catch(error => {
                    console.error("Fehler beim Zurücksetzen:", error);
                    setAlertTitle("Error");
                    setAlertMessage(`Fehler beim Zurücksetzen: ${error.message}`);
                    setOpenAlert(true);
                    setIsResetting(false);
                });
        };

        // Nach Bestätigung fragen
        if (window.confirm("Do you really want to delete all task data? This process cannot be undone.")) {

            executeReset();
        }
    };

    // Korrigierte Funktion zum Laden von initialen Bildern
    const getInitialImageFortaskId = (taskId) => {
        // Statt useState verwenden wir einfach einen direkten Zugriff auf den Parameter
        const taskIdToUse = taskId || parseInt(new URLSearchParams(window.location.search).get("taskid"), 10);

        // Einfache Bildpfaderstellung
        const taskSpecificPath = `/initial_images/${taskIdToUse}.png`;

        // Direkt das Array mit dem Bildpfad zurückgeben
        console.log(`Initialbild für Task ${taskIdToUse}: ${taskSpecificPath}`);
        return [taskSpecificPath];
    };

    const loadSpecifictaskIteration = (taskId, iterationNum) => {
        console.log(`Lade spezifische Iteration ${iterationNum} für Benutzer ${taskId}`);

        // Verwende den task_images Endpunkt direkt, der automatisch Bilder generiert wenn sie fehlen
        fetch(`https://genfashioneeg.medien.ifi.lmu.de/api/task_images/${taskId}/${iterationNum}`)
            .then(response => response.json())
            .then(imageData => {
                if (imageData.error) {
                    throw new Error(imageData.error);
                }

                console.log(`Bilder für Iteration ${iterationNum} erhalten:`, imageData);

                setCurrentIteration(iterationNum);
                setCurrentImageIndex(0);

                if (imageData.images && imageData.images.length > 0) {
                    const serverImages = imageData.images.map(
                        img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                    );
                    console.log("Bilder für Iteration geladen:", serverImages);
                    setCurrentImages(serverImages);
                    setImagesLoaded(true);

                    // Wenn Bilder neu generiert wurden, eine Meldung anzeigen
                    if (imageData.regenerated) {
                        console.log("Bilder wurden für diese Iteration neu generiert.");
                        setAlertTitle("Hinweis");
                        setAlertMessage(`Bilder für Iteration ${iterationNum} wurden automatisch generiert.`);
                        setOpenAlert(true);
                    }

                    // Jetzt laden wir die Bewertungsdaten für diese Iteration
                    return fetch(`https://genfashioneeg.medien.ifi.lmu.de/api/ratings/${taskId}`)
                        .then(response => response.json());
                } else {
                    throw new Error(`Keine Bilder für Iteration ${iterationNum} gefunden`);
                }
            })
            .then(data => {
                if (!data) return;  // Falls kein zweiter API-Aufruf stattfand

                const iterationKey = `it${iterationNum}`;
                if (data[iterationKey]) {
                    // Aktualisiere die bereits bewerteten Bilder
                    const ratedImagesMap = { ...ratedImages };
                    if (data[iterationKey].index) {
                        data[iterationKey].index.forEach((imageIndex, idx) => {
                            const key = `${iterationNum}_${imageIndex}`;
                            ratedImagesMap[key] = true;
                        });
                    }
                    setRatedImages(ratedImagesMap);
                }
            })
            .catch(error => {
                console.error(`Fehler beim Laden der Iteration ${iterationNum}:`, error);
                setAlertTitle("Fehler");
                setAlertMessage(`Fehler beim Laden der Iteration ${iterationNum}: ${error.message}`);
                setOpenAlert(true);
            });
    };

    // Funktion zum manuellen Laden einer bestimmten Iteration
    const handleIterationNavigation = (iterationNumber) => {
        if (isNaN(iterationNumber) || iterationNumber < 0) {
            setAlertTitle("Ungültige Iteration");
            setAlertMessage("Bitte geben Sie eine gültige Iterationsnummer ein (0 oder höher).");
            setOpenAlert(true);
            return;
        }

        // URL aktualisieren
        const currentUrl = new URL(window.location.href);
        currentUrl.searchParams.set("iteration", iterationNumber.toString());
        window.history.replaceState({}, '', currentUrl.toString());

        // Iteration laden
        loadSpecifictaskIteration(taskId, iterationNumber);
    };

    // ########## UI ####################
    return (
        <div style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            // height: '100vh',
            width: '100%',
        }} >
            <div style={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                // height: '100vh',
                width: '100%',
            }}>

                <div style={{
                    position: 'absolute',
                    top: '10px',
                    left: '10px',
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'flex-start'
                }}>
                    <div style={{ display: 'flex', marginBottom: '10px' }}>
                        <Button
                            onClick={handleNewtask}
                            variant="contained"
                            color="white"
                            startIcon={<CheckroomIcon />}
                            size="small"
                        >
                            I am Satisfied with {taskId}
                        </Button>
                        <Button
                            onClick={resettaskID}
                            variant="contained"
                            color="white"
                            startIcon={<DeleteIcon />}
                            size="small"
                            style={{ marginLeft: '10px' }}

                        >
                            Delete all tasks
                        </Button>
                    </div>
                    <div style={{ width: '100%', marginTop: '5px', display: 'flex', justifyContent: 'flex-start' }}>
                        <Button
                            onClick={() => setShowInitialImage(prev => !prev)}
                            variant="outlined"
                            color='black'
                            size="small"
                            style={{ fontSize: '0.7rem' }}
                        >
                            {showInitialImage ? "Hide" : "Unhide"} Traget Image
                        </Button>
                    </div>

                    {showInitialImage && (
                        <div style={{ width: '200px', marginTop: '5px' }}>
                            <img
                                src={getInitialImageFortaskId(taskId)[0]}
                                alt={`Initial-Bild für Task ${taskId}`}
                                style={{
                                    width: '100%',
                                    border: '1px solid #ccc',
                                    borderRadius: '4px',
                                    padding: '2px'
                                }}
                                onError={(e) => {
                                    console.error("Fehler beim Laden des Initialbildes:", e);
                                    console.log("Bild-URL:", getInitialImageFortaskId(taskId)[0]);
                                    // Lade das Bild erneut
                                    e.target.src = getInitialImageFortaskId(taskId)[0] + "?reload=" + new Date().getTime();
                                }}
                            />
                            <div style={{
                                fontSize: '12px',
                                textAlign: 'center',
                                marginTop: '2px',
                                color: '#666'
                            }}>
                                Your Target
                            </div>
                        </div>
                    )}
                </div>
                <div style={{
                    position: 'relative',
                    width: '100%',
                    maxWidth: '600px',
                    marginBottom: '20px',
                    padding: '10px',
                    display: 'flex',
                    flexDirection: 'column',
                }}>
                </div>
            </div>

            <div style={{
                position: 'relative',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                width: '100%',
                maxWidth: '600px'
            }}>
                <div style={{ width: '100%', textAlign: 'center' }}>
                    <img
                        src={currentImages[currentImageIndex]}
                        alt={`Bild ${currentImageIndex + 1}`}
                        style={{ maxWidth: '100%', maxHeight: '50vh', padding: '5px' }}
                        onError={(e) => {
                            console.error("Fehler beim Laden des Bildes:", e);
                            console.log("Bild-URL:", currentImages[currentImageIndex]);
                            // Lade das Bild erneut
                            e.target.src = currentImages[currentImageIndex] + "?reload=" + new Date().getTime();
                        }}
                    />

                    {showPreview && (
                        <div style={{
                            position: 'absolute',
                            top: '20',
                            right: '10px',
                            background: 'rgba(0,0,0,0.7)',
                            color: 'white',
                            padding: '5px 10px',
                            borderRadius: '5px',
                            fontSize: '14px'
                        }}>
                            Recording brain activity
                        </div>
                    )}
                </div>
            </div>

            {!showPreview && (
                <>
                    <div style={{ width: '100%', maxWidth: '400px', margin: '20px 0' }}>
                        <DiscreteSlider onChange={(value) => setNewRating(value)} value={newRating} />
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'center', gap: '10px', marginTop: '10px' }}>
                        <Button
                            onClick={handleAddRating}
                            variant="contained"
                            color='gray'
                        >
                            Confirm Rating
                        </Button>

                        {/* <Button
                            onClick={handleNoOpinion}
                            variant="outlined"
                            color="black"
                        >
                            No Opinion
                        </Button> */}
                    </div>
                </>
            )}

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