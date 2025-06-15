import { Fragment } from "react";
import React, { useState, useEffect } from 'react';
import DiscreteSlider from './discreteslider';
import { Button } from '@mui/material';

export function Overlay({ isOpen, onClose, children }) {
    // Initialisieren mit einem Default-Bild-Array statt 0
    const [currentImages, setCurrentImages] = useState(0);
    const [ratedImages, setRatedImages] = useState({});
    const [currentIteration, setCurrentIteration] = useState(0);
    const [userId, setUserId] = useState(null);

    // Diese Funktion lädt die Bilder für eine bestimmte User-ID
    const getFirstGeneratedImageOfIt = (id) => {
        console.log(`Lade Bilder für Benutzer ${id}`);
        fetch(`https://genfashioneeg.medien.ifi.lmu.de/api/ratings/${id}`)
            // HTTP Response -> Json & .then für asynchrone Antwortverarbeitung
            .then(response => response.json())
            .then(data => {
                console.log("Daten vom Server erhalten:", data);
                const ratedImagesMap = {};

                //höchste It finden und setzen
                let highestIteration = 0;
                //höchste it finden
                Object.keys(data).forEach(iterKey => {
                    //in zahl umwandeln basis 10 für korrekte umwandlung
                    const iteration = parseInt(iterKey.replace("it", ""), 10);
                    //korret und aktuelle höher als bisher höchste?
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

                if (data[currentIterKey] && data[currentIterKey].images) {
                    // Server-URL 
                    const serverImages = data[currentIterKey].images.map(
                        // URLS zeigen direkt auf Bildresourcen auf dem Server
                        img => `https://genfashioneeg.medien.ifi.lmu.de/api/images/${img}`
                    );
                    // Aktualisieren mit Server-Pfaden
                    console.log("Setze Bildpfade:", serverImages);
                    setCurrentImages(serverImages);
                }
            })
            .catch(error => console.error(`Fehler beim Laden der Bewertungen für Benutzer ${id}:`, error));
    };

    // Laden der Benutzerdaten, wenn die Komponente gemountet wird
    useEffect(() => {
        // Versuche, die Benutzer-ID aus dem lokalen Speicher zu laden
        const savedUserId = localStorage.getItem('currentUserId');

        if (savedUserId) {
            // Wenn eine gespeicherte ID existiert, parse sie und setze den State
            const parsedId = parseInt(savedUserId, 10);
            setUserId(parsedId);

            // Lade die Daten für diesen Benutzer
            getFirstGeneratedImageOfIt(parsedId);
        } else {
            // Wenn keine ID existiert, können wir vorläufig 1 verwenden oder eine neue erstellen
            // Das hängt von Ihrer Anwendungslogik ab
            console.log("Keine gespeicherte Benutzer-ID gefunden. Verwende Standard-ID 1");
            getFirstGeneratedImageOfIt(1); // Default: Benutzer 1
        }
    }, []); // Leeres Abhängigkeitsarray bedeutet, dass dieser Effekt nur einmal beim Mounten ausgeführt wird
    return (
        <div>
            {isOpen && (
                <div >
                    <div onClick={onClose} />
                    {/* <div >
                        <div > */}
                    <div style={{
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'center',
                        justifyContent: 'center',
                        height: '100vh',
                        width: '100%',
                    }}>

                        {/* <div style={{ display: 'flex', position: 'absolute', top: '10px', left: '10px' }}>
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
                                </div> */}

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
                                    src={currentImages[0]}
                                    style={{ maxWidth: '100%', maxHeight: '50vh', padding: '5px' }}
                                    alt="Generated fashion"
                                />
                            </div>
                        </div>


                        {/* <div style={{ width: '100%', maxWidth: '400px', margin: '20px 0' }}>
                                    <DiscreteSlider onChange={(value) => setNewRating(value)} value={newRating} />
                                </div> */}


                        <div style={{ display: 'flex', justifyContent: 'center', gap: '10px', marginTop: '10px' }}>
                            <Button
                                onClick={onClose}
                                variant="contained"
                                color="primary"
                            >
                                Start
                            </Button>
                        </div>

                    </div>
                    {children}
                </div>
            )}
        </div>
    );
}

export default Overlay;