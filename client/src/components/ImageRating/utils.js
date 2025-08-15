
export const getInitialImageForTaskId = (uuid, taskId) => {

    // Create image path
    const taskSpecificPath = `/api/images/${uuid}/task_${taskId}_target.png`;

    // Get current cache-busting version 
    let cacheVersion;
    try {
        cacheVersion = localStorage.getItem('initialsVersion') || Date.now().toString();
    } catch (e) {
        cacheVersion = Date.now().toString();
    }

    // Bust browser cache 
    const cacheBustedPath = `${taskSpecificPath}?v=${cacheVersion}`;

    // return the array with the image path
    console.log(`Initial image for Task ${taskId}: ${cacheBustedPath}`);
    return cacheBustedPath;
};

// export const updateUrlWithTaskAndIteration = (taskId, iteration) => {
//     try {
//         const currentUrl = new URL(window.location.href);
//         if (taskId) currentUrl.searchParams.set("taskid", taskId.toString());
//         if (iteration !== undefined) currentUrl.searchParams.set("iteration", iteration.toString());
//         window.history.replaceState({}, '', currentUrl.toString());
//     } catch (e) {
//         // Fallback: build URL manually and update location safely
//         try {
//             const params = new URLSearchParams(window.location.search);
//             if (taskId) params.set('taskid', String(taskId));
//             if (iteration !== undefined) params.set('iteration', String(iteration));
//             const base = `${window.location.origin}${window.location.pathname}`;
//             const newUrl = `${base}?${params.toString()}`;
//             try {
//                 window.history.replaceState({}, '', newUrl);
//             } catch {
//                 window.location.search = `?${params.toString()}`;
//             }
//         } catch {
//             // As last resort - do nothing
//         }
//     }
// };