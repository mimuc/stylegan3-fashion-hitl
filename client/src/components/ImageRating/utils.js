export const getInitialImageForTaskId = (taskId) => {
    // Instead of useState we use direct access to the parameter
    let taskIdToUse = taskId;
    if (!taskIdToUse) {
        try {
            const fromUrl = new URLSearchParams(window.location.search).get("taskid");
            const parsed = parseInt(fromUrl, 10);
            taskIdToUse = Number.isFinite(parsed) && parsed > 0 ? parsed : 1;
        } catch {
            taskIdToUse = 1;
        }
    }

    // Simple image path creation
    const taskSpecificPath = `/initial_images/${taskIdToUse}.png`;

    // Get current cache busting version (updated after randomization)
    let currentVersion;
    try {
        currentVersion = localStorage.getItem('initialsVersion') || Date.now().toString();
    } catch (e) {
        currentVersion = Date.now().toString();
    }

    // Bust browser cache so shuffled images take effect immediately
    const cacheBustedPath = `${taskSpecificPath}?v=${currentVersion}`;

    // Directly return the array with the image path
    console.log(`Initial image for Task ${taskIdToUse}: ${cacheBustedPath}`);
    return [cacheBustedPath];
};

export const updateUrlWithTaskAndIteration = (taskId, iteration) => {
    try {
        const currentUrl = new URL(window.location.href);
        if (taskId) currentUrl.searchParams.set("taskid", taskId.toString());
        if (iteration !== undefined) currentUrl.searchParams.set("iteration", iteration.toString());
        window.history.replaceState({}, '', currentUrl.toString());
    } catch (e) {
        // Fallback: build URL manually and update location safely
        try {
            const params = new URLSearchParams(window.location.search);
            if (taskId) params.set('taskid', String(taskId));
            if (iteration !== undefined) params.set('iteration', String(iteration));
            const base = `${window.location.origin}${window.location.pathname}`;
            const newUrl = `${base}?${params.toString()}`;
            try {
                window.history.replaceState({}, '', newUrl);
            } catch {
                window.location.search = `?${params.toString()}`;
            }
        } catch {
            // As last resort, do nothing
        }
    }
};