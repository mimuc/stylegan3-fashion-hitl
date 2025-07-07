import React, { useState, useEffect } from 'react';
import DiscreteSlider from './discreteslider';
import { Button, IconButton, Dialog, DialogActions, DialogContent, DialogContentText, DialogTitle } from '@mui/material';
import PersonAddIcon from '@mui/icons-material/PersonAdd';
import DeleteIcon from '@mui/icons-material/Delete';
import { useLocation } from "react-router-dom";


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
    const [userId, setUserId] = useState(1);
    const [ratedImages, setRatedImages] = useState({});
    const [userDataInitialized, setUserDataInitialized] = useState(false);
    const [isResetting, setIsResetting] = useState(false);
    const [showPreview, setShowPreview] = useState(false);
    const [previewTimer, setPreviewTimer] = useState(null);

    // Laden/Erstellen Benutzerdaten, immer aufgerufen, wenn komponente geladen oder sich in dem Abhängigkeiten der Arrays
    // am ende was ändert
    useEffect(() => {
        // Überprüfen, ob gerade zurückgesetzt wird - in diesem Fall nichts tun
        if (isResetting) {
            return;
        }
        // wiederholte inizialisierung verhindern
        if (!userDataInitialized) {
            // const location = useLocation();
            // const queryParams = new URLSearchParams(location.search);
            // const userId = queryParams.get("userid");
            // const isUserIdSet = userId !== null && userId.trim() !== "";
            const isUserIdSet = false;
            

            // User-ID aus lokalen Speicher?
            const savedUserId = localStorage.getItem('currentUserId');

            if (isUserIdSet) {
                // Wenn eine User-ID in der URL vorhanden ist, diese verwenden
                const parsedId = parseInt(userId, 10);
                setUserId(parsedId);
                loadUserData(parsedId);
                setUserDataInitialized(true);
            } else if (savedUserId) {
                const parsedId = parseInt(savedUserId, 10);
                setUserId(parsedId);
                //  Bewertungen für nutzer vom Server laden
                loadUserData(parsedId);
                // Benutzer daten jetzt initialisiert
                setUserDataInitialized(true);
            } else {
                // keine ID? Dann neuen Nutzer erstellen
                createNewUserFile();
            }
        }
    }, [userDataInitialized, isResetting]);

    // rufe endpunkt auf, der die Bewertungsdaten für User X abruft
    const loadUserData = (id) => {
        fetch(`https://genfashioneeg.medien.ifi.lmu.de/api/ratings/${id}`)

            .then(response => response.json())
            .then(data => {
                // Konviertiertes JSON als data object + Hauptlogik
                console.log(`Bewertungsdaten für Benutzer ${id} geladen:`, data);
                //  speichert später alle bewerteten Bilder, um schnell zu übersprüfen ob schon bewertet
                const ratedImagesMap = {};

                //  object durchgehen
                Object.keys(data).forEach(iterKey => {
                    // Iterationsschlüssel extrahieren (z.B. it0, it1, -> 0,1)
                    const iteration = iterKey.replace("it", "");
                    // Für jedes Bild entsprechenden Key setzen  der bestimmten It.
                    // Prüft, ob der Iterationsschlüssel im Datenobjekt existiert und ob er einen index - Array enthält
                    // verhindert Fehler, falls die Datenstruktur nicht der erwarteten Form entspricht

                    if (data[iterKey] && data[iterKey].index) {
                        // iteration über bild indizes die bereits bewertet wurden
                        data[iterKey].index.forEach((imageIndex, idx) => {
                            //schlüssel für bewertetes Bild
                            const key = `${iteration}_${imageIndex}`;
                            // makiert als bewertet
                            ratedImagesMap[key] = true;
                        });
                    }
                });

                //höchste It finden und setzen
                let highestIteration = 0;
                //höchste it finden
                Object.keys(data).forEach(iterKey => {
                    // wieder it nr in zahl umwandeln basis 10 für korrekte umwandlung
                    const iteration = parseInt(iterKey.replace("it", ""), 10);
                    //korret und aktuelle höher als biher höchste?
                    if (!isNaN(iteration) && iteration > highestIteration) {
                        // setze wert
                        highestIteration = iteration;
                    }
                });

                // Map aller Bilder in Rated Images
                setRatedImages(ratedImagesMap);
                //setzte it auf höchst gefundene 
                setCurrentIteration(highestIteration);

                // Schlüssel für die höchste It
                const currentIterKey = `it${highestIteration}`;

                // Immer generierte Bilder verwenden, auch wenn Iteration 0 ist
                if (data[currentIterKey] && data[currentIterKey].images) {
                    // Server-URL 
                    const serverImages = data[currentIterKey].images.map(
                        // URLS zeigen direkt auf Bildresourcen auf dem Server
                        img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                    );
                    // Aktualisieren mit Server-Pfaden
                    console.log("Bild-URLs:", serverImages);
                    setCurrentImages(serverImages);
                    setImagesLoaded(true);
                } else {
                    // keine Bilder für die aktuelle Iteration vorhanden sind, nimm generierte
                    console.log("Keine Bilder für die aktuelle Iteration gefunden, fordere neue an... X");
                    fetch(`https://genfashioneeg.medien.ifi.lmu.de/api/get_initial_images/${id}`).then(response => response.json())
                        .then(imageData => {
                            console.log("Response von get_initial_images:", imageData);
                            if (imageData.error == "" && imageData.images && imageData.images.length > 0) {
                                const serverImages = imageData.images.map(
                                    img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                                );
                                setCurrentImages(serverImages);
                                setImagesLoaded(true);

                            } else {
                                console.error(`Error when generating images: No images returned from server. Response: ${imageData.error}`);
                                setCurrentImages(placeholderImage);
                            }
                        })
                        .catch(error => console.error("Fehler beim Laden der generierten Bilder:", error));
                }
            })
            .catch(error => console.error(`Fehler beim Laden der Bewertungen für Benutzer ${id}:`, error));
    };

    // Lädt user daten automatisch neu wenn sich die Ähngen userId oder userDataInitialized ändern
    // Wichtig z.B. bei Reset, Aktuelle Daten neu gerendert werden oder New User angelegt wird
    useEffect(() => {
        if (userDataInitialized && userId) {
            loadUserData(userId);
        }
    }, [userId, userDataInitialized]);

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
            return newIteration;
        });
    };

    // Erstellung automatisch beim Laden oder manueller Nutzerklick
    const createUserCommon = (isManualCreation = false) => {
        // Wenn manuelle Erstellung, dann Reset-Prozess aktivieren
        if (isManualCreation) {
            //andere automatische Initialisierungen verhindern
            setIsResetting(true);
        }

        // Post-Anfrage -> Erstellen eines neuen Benutzers
        fetch("https://genfashioneeg.medien.ifi.lmu.de/api/create_user", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({})
        })
            .then(response => response.json())
            //JSON als data Objekt 
            .then(data => {
                console.log("Neuer Benutzer erstellt:", data);
                const newUserId = data.userId;

                // State-Updates
                localStorage.setItem('currentUserId', newUserId.toString());
                setUserId(newUserId);
                setRatedImages({});
                setUserDataInitialized(true);
                setCurrentIteration(0);
                setCount(0);
                setCurrentImageIndex(0);
                setHasRated(false);
                setNewRating(0);
                // Sofort generierte Bilder laden

                // ##################### IMAGE GENERATION #########################################

                // Server-Anfrage für generierte Bilder senden
                fetch(`https://genfashioneeg.medien.ifi.lmu.de/api/get_initial_images/${newUserId}`)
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
                    setAlertTitle("New User Created");
                    setAlertMessage(`User ${newUserId} was successfully created. The iteration starts again at 0.`);
                    setOpenAlert(true);
                }
            })
            .catch(error => {
                if (isManualCreation) {
                    setAlertTitle("Error");
                    setAlertMessage("There was an error creating a new user. Please try again.");
                    setOpenAlert(true);
                    setIsResetting(false);
                }
            });
    };

    // Automatische Erstellung beim ersten Laden
    const createNewUserFile = () => {
        createUserCommon(false);
    };

    // Manuelle Erstellung durch Benutzerinteraktion
    const handleNewUser = () => {
        createUserCommon(true);
    };


    const handleAddRating = () => {
        // Bild bereits bewertet ? Erstelle Schlüssel für das aktuelle Bild,
        // aus der Iteration und dem Bildindex
        const imageKey = `${currentIteration}_${currentImageIndex}`;

        // Prüfen der Bewertungsgröße - falls 0, verwende 0 als Standardwert
        const ratingValue = newRating === 0 ? 0 : newRating;

        //Aktuelles Bild bereits bewertet? Gehe einfach zum nächsten Bild
        if (ratedImages[imageKey]) {
            console.log("Bild wurde bereits bewertet, gehe zum nächsten Bild");
            // Zum nächsten Bild gehen
            setCurrentImageIndex((prevIndex) => (prevIndex + 1) % currentImages.length);
            setNewRating(0);
            return;
        }

        // Verhindern zusätzlicher Bewertungen nochmal markieren um sicher zu gehen
        setRatedImages(prev => ({ ...prev, [imageKey]: true }));

        console.log(`Sending rating ${newRating} for image ${currentImageIndex} in iteration ${currentIteration}`);

        fetch("https://genfashioneeg.medien.ifi.lmu.de/api/ratings", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                rating: ratingValue,
                imageIndex: currentImageIndex,
                iteration: currentIteration,
                userId: userId
            }),
        })
            .then(response => response.json())
            .then(data => {
                console.log("Rating submitted successfully:", data);
                // Bild als bewertet markieren
                setRatedImages(prev => ({ ...prev, [imageKey]: true }));
                const newCount = count + 1;
                setCount(newCount);
                setHasRated(true);

                // Zum nächsten Bild gehen und den Vorschau
                const nextIndex = (currentImageIndex + 1) % currentImages.length;
                setCurrentImageIndex(nextIndex);
                setNewRating(0);
                setHasRated(false);

                // Verzögerung dann die 3 sek image starten
                setTimeout(() => {
                    startImage3sec();
                }, 500);

                // Nach 4 Bewertungen zur nächsten Iteration
                if (count === 3) {
                    additeration();
                    setCount(0);

                    // Neue Iteration beginnen, neu generierte Bilder
                    if (data.newImagesAvailable && data.images) {
                        const serverImages = data.images.map(
                            img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                        );
                        setCurrentImages(serverImages);
                        console.log("Neue Bilder:", serverImages);
                    }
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

        console.log(`Sending "No Opinion" for image ${currentImageIndex} in iteration ${currentIteration}`);

        fetch("https://genfashioneeg.medien.ifi.lmu.de/api/ratings", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                rating: "NaN",
                imageIndex: currentImageIndex,
                iteration: currentIteration,
                userId: userId
            }),
        })
            .then(response => response.json())
            .then(data => {
                console.log("No Opinion submitted successfully:", data);
                // Bild als bewertet markieren, sichterstellen das richtig im state 
                setRatedImages(prev => ({ ...prev, [imageKey]: true }));
                // Zähler des bewerteten Bildes um 1 erhöhen
                const newCount = count + 1;
                setCount(newCount);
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

                    //Neue It, lade neuen Bilder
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

    const resetUserID = () => {

        setAlertTitle("Reset user IDs");
        setAlertMessage("All user data will be deleted! This action cannot be undone. Do you want to proceed?");

        // Dialog öffnen und auf Bestätigung warten
        const executeReset = () => {
            // Markiere Reset-Prozess aktiv 
            setIsResetting(true);


            setRatedImages({});
            setCurrentIteration(0);
            setCount(0);
            setCurrentImageIndex(0);
            setHasRated(false);
            setNewRating(0);

            //############################## NO IMAGE GENERATION ANYMORE ####################

            // API-Aufruf zum Löschen von allen Dateien
            fetch("https://genfashioneeg.medien.ifi.lmu.de/api/delete_all_userIDs", {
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
                    console.log("Alle Benutzerdaten gelöscht:", data);


                    setAlertTitle("Confirmation");
                    setAlertMessage("All user data has been deleted. A first new user is created...");
                    setOpenAlert(true);

                    // Lokalen Speicher leeren, damit kein anderer Prozess zwischendurch einen Benutzer erstellt
                    localStorage.removeItem('currentUserId');

                    // Sicherstellen -> keine race condition 
                    setTimeout(() => {
                        // Direk neuen Benutzer zu erstellen
                        fetch("https://genfashioneeg.medien.ifi.lmu.de/api/create_user", {
                            method: "POST",
                            headers: {
                                "Content-Type": "application/json",
                            },
                            body: JSON.stringify({})
                        })
                            .then(response => response.json())
                            .then(userData => {


                                handleCloseAlert();
                                setAlertTitle("Confirmation");
                                setAlertMessage(`New user with ID ${userData.userId} has been created.`);
                                setOpenAlert(true);

                                // User-ID setzen
                                const newId = userData.userId;
                                localStorage.setItem('currentUserId', newId.toString());
                                setUserId(newId);

                                // Reset-Prozess ist deaktiviert
                                setIsResetting(false);
                                setUserDataInitialized(true);
                            })
                            .catch(err => {
                                setAlertTitle("Error");
                                setAlertMessage(`Error when creating a new user: ${err.message}`);
                                setOpenAlert(true);

                                // Auch bei Fehler Reset-Prozess beenden
                                setIsResetting(false);
                            });
                    }, 1000);
                })
                .catch(error => {
                    console.error("Error when deleting user data :", error);
                    setAlertTitle("Error");
                    setAlertMessage(`Error when deleting user data: ${error.message}. Please try again.`);
                    setOpenAlert(true);
                });
        };

        // Benutzer nach Bestätigung fragen
        if (window.confirm("Do you really want to delete all user data? This process cannot be undone.")) {
            // Sicherstellen, dass keine anderen Anfragen laufen
            executeReset();
        }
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
        }}>

            <div style={{ display: 'flex', position: 'absolute', top: '10px', left: '10px' }}>
                <Button
                    onClick={handleNewUser}
                    variant="contained"
                    color="primary"
                    startIcon={<PersonAddIcon />}
                    size="small"
                >
                    New User (ID: {userId})
                </Button>
                <Button
                    onClick={resetUserID}
                    variant="contained"
                    color="error"
                    startIcon={<DeleteIcon />}
                    size="small"
                    style={{ marginLeft: '10px' }}
                >
                    Delete all Users
                </Button>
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
                            color="primary"
                        >
                            Confirm Rating
                        </Button>

                        <Button
                            onClick={handleNoOpinion}
                            variant="outlined"
                            color="primary"
                        >
                            No Opinion
                        </Button>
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