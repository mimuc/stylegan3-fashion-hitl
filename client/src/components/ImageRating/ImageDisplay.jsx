import React, { useState, useEffect } from 'react';

const ImageDisplay = ({
    currentImages,
    currentImageIndex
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
        <div className='newImageContainer'>
            <h2>New Designed Dress</h2>
            {currentImages && currentImages.length > 0 && currentImages[currentImageIndex] ? (
                <img className='newImage'
                    src={currentImages[currentImageIndex]}
                    alt={`Bild ${currentImageIndex + 1}`}
                    style={{
                        transition: 'opacity 0.5s ease-in-out',
                        opacity: fadeIn ? 1 : 0.5 
                    }}
                    onError={(e) => {
                        console.error("Fehler beim Laden des Bildes:", e);
                        e.target.src = currentImages[currentImageIndex] + "?reload=" + new Date().getTime();
                    }}
                />
            ) : (
                <div className='newImage'
                     style={{
                        transition: 'opacity 0.5s ease-in-out',
                        opacity: fadeIn ? 1 : 0.5 
                    }}>
                    Loading new task images...
                </div>
            )}
        </div>
    );
};

export default ImageDisplay;