import React from 'react';

const ImageDisplay = ({
    currentImages,
    currentImageIndex,
    showPreview
}) => {
    return (
        <div style={{ width: '100%', textAlign: 'center', position: 'relative' }}>
            <img
                src={currentImages[currentImageIndex]}
                alt={`Bild ${currentImageIndex + 1}`}
                style={{ maxWidth: '100%', maxHeight: '50vh', padding: '5px' }}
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