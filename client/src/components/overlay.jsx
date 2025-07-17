import { Fragment } from "react";
import React, { useState, useEffect } from 'react';
import { Button } from '@mui/material';

export function Overlay({ isOpen, onClose, children, timer }) {
    const [initialImage, setInitialImage] = useState("");
    const [userId, setUserId] = useState(null);
    const queryParams = new URLSearchParams(window.location.search);
    const taskIdParam = queryParams.get("taskid");

    useEffect(() => {
        const savedUserId = localStorage.getItem('currentUserId');

        if (savedUserId) {
            const parsedId = parseInt(savedUserId, 10);
            setUserId(parsedId);

            const specificImagePath = `/initial_images/${taskIdParam}.png`;

            const img = new Image();
            img.onload = () => {
                console.log(`Bild ${specificImagePath} erfolgreich geladen`);
                setInitialImage(specificImagePath);
            };
            img.onerror = () => {
                console.log(`Bild ${specificImagePath} nicht gefunden, verwende Standard`);
                setInitialImage('/initial_images/default.png');
            };
            img.src = specificImagePath;
        } else {
            console.log("Keine gespeicherte Benutzer-ID gefunden. Verwende Standard-ID 1");
            setInitialImage('/initial_images/default.png');
        }
    }, []);

    // Diese Funktion startet den Timer und schließt das Overlay
    const handleStartAndClose = () => {
        // Timer starten, wenn vorhanden
        if (timer && typeof timer.start === 'function') {
            console.log("Timer wird gestartet...");
            timer.start();
        } else {
            console.log("Timer nicht verfügbar oder hat keine start-Methode");
        }

        // Overlay schließen
        onClose();
    };

    return (
        <div>
            {isOpen && (
                <div>
                    <div onClick={onClose} />
                    <div style={{
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'center',
                        justifyContent: 'center',
                        height: '100vh',
                        width: '100%',
                    }}>
                        <div style={{
                            position: 'relative',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            width: '100%',
                            maxWidth: '600px'
                        }}>
                            <div style={{ width: '100%', textAlign: 'center' }}>
                                {initialImage ? (
                                    <img
                                        src={initialImage}
                                        style={{ maxWidth: '100%', maxHeight: '50vh', padding: '5px' }}
                                        alt="Generated fashion"
                                    />
                                ) : (
                                    <p>Lade Bild...</p>
                                )}
                            </div>
                        </div>

                        <div style={{ display: 'flex', justifyContent: 'center', gap: '10px', marginTop: '10px' }}>
                            <Button
                                onClick={handleStartAndClose}  // Neue Funktion statt onClose
                                variant="contained"
                                color="white"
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