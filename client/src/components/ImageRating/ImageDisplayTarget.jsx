import React, { useState, useEffect } from 'react';
import { getInitialImageForTaskId } from './utils';

const ImageDisplayTarget = ({
    taskId
}) => {
    const [fadeIn, setFadeIn] = useState(false);
    const [imageKey, setImageKey] = useState(0); // Force re-render of image

    // Effect for smooth transition when image changes
    useEffect(() => {
        setFadeIn(false);
        const timer = setTimeout(() => {
            setFadeIn(true);
        }, 50); // Short delay for the fade effect
        return () => clearTimeout(timer);
    }, [taskId, imageKey]);

    // Listen for randomization events to refresh the image
    useEffect(() => {
        const handleStorageChange = (e) => {
            if (e.key === 'initialsVersion') {
                setImageKey(prev => prev + 1); // Force image component re-render
            }
        };

        window.addEventListener('storage', handleStorageChange);
        return () => window.removeEventListener('storage', handleStorageChange);
    }, []);

    return (
        <div className='targetImageContainer'>
            <h2>Target Dress</h2>
            {taskId ? (
                <img
                    key={imageKey} // Force re-mount when imageKey changes
                    className='targetImage'
                    src={getInitialImageForTaskId(taskId)[0]}
                    alt={`Target Image for Task ${taskId}`}
                    style={{
                        transition: 'opacity 0.5s ease-in-out',
                        opacity: fadeIn ? 1 : 0.5
                    }}
                    onError={(e) => {
                        console.error("Error loading image:", e);
                        e.target.src = getInitialImageForTaskId(taskId)[0] + "?reload=" + new Date().getTime();
                    }}
                />
            ) : (
                <div className='targetImage' style={{
                    transition: 'opacity 0.5s ease-in-out',
                    opacity: fadeIn ? 1 : 0.5
                }}>
                    Loading new task images...
                </div>
            )}
        </div>
    );
};

export default ImageDisplayTarget;