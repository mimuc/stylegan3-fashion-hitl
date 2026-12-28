import { useState, useEffect } from 'react';

export default function useTaskData() {
    // Start with the task of the URL. Any other start value would load that task first and overwrite its duration.
    const [taskId, setTaskId] = useState(
        () => parseInt(new URLSearchParams(window.location.search).get("taskid"), 10) || 0
    );
    // const [taskDataInitialized, setTaskDataInitialized] = useState(false);

    useEffect(() => {
        const queryParams = new URLSearchParams(window.location.search);
        const taskIdParam = queryParams.get("taskid");
        // parse to int and set to 0 as fallback
        const idToUse = parseInt(taskIdParam, 10) || 0;

        localStorage.setItem('currentTaskId', idToUse.toString());
        setTaskId(idToUse);
    }, []);

    const resetAllTaskData = () => {
        setTaskId(0);
        localStorage.removeItem('currentTaskId');
        localStorage.removeItem('currentIteration');
    };

    return {
        taskId,
        setTaskId,
        resetAllTaskData
    };
}
