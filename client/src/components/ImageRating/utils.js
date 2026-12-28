
// "/study/free" -> "/study/completed", "/rate" -> "/rate/completed", "/free" -> "/free/completed"
export const getCompletedPath = () =>
    `/${window.location.pathname.split('/')[1]}/completed${window.location.search}`;

// Link that starts a new session and keeps the latent space of the current link
export const getStartPath = (path) => {
    const space = new URLSearchParams(window.location.search).get('space');
    return space ? `${path}?space=${space}` : path;
};

export const getInitialImageForTaskId = (uuid, taskId) => {

    // Create image path
    const taskSpecificPath = `/api/images/${uuid}/task${taskId}_target.png`;

    // Get current cache-busting version 
    let cacheVersion;
    try {
        cacheVersion = localStorage.getItem('initialsVersion');
        if (!cacheVersion) {
            cacheVersion = Date.now().toString();
            localStorage.setItem('initialsVersion', cacheVersion);
        }
    } catch (e) {
        cacheVersion = Date.now().toString();
    }

    // Bust browser cache 
    const cacheBustedPath = `${taskSpecificPath}?v=${cacheVersion}`;

    // return the array with the image path
    console.log(`Initial image for Task ${taskId}: ${cacheBustedPath}`);
    return cacheBustedPath;
};

