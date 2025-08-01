import React, { useState, useEffect } from 'react';

const ImageDisplay = ({
    currentImages,
    currentImageIndex,
    showPreview
}) => {
    const [fadeIn, setFadeIn] = useState(false);

    // Effekt für sanften Übergang beim Bildwechsel
    useEffect(() => {
        setFadeIn(false);
        const timer = setTimeout(() => {
            setFadeIn(true);
        }, 50); // Kurze Verzögerung für den Fade-Effekt
        return () => clearTimeout(timer);
    }, [currentImageIndex, currentImages]);

    return (
        <div style={{ width: '100%', textAlign: 'center', position: 'relative' }}>
            <img
                src={currentImages[currentImageIndex]}
                alt={`Bild ${currentImageIndex + 1}`}
                style={{
                    maxWidth: '100%',
                    maxHeight: '50vh',
                    padding: '5px',
                    transition: 'opacity 0.5s ease-in-out',
                    opacity: fadeIn ? 1 : 0.5 // Sanfter Übergang
                }}
                onError={(e) => {
                    console.error("Fehler beim Laden des Bildes:", e);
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
    );
};

export default ImageDisplay;