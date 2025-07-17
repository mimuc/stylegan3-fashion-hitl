const createTimer = () => {
    let duration = 0;
    let timerActive = false;
    let intervalId = null;

    const start = () => {
        if (timerActive) return;
        timerActive = true;
        intervalId = setInterval(() => {
            duration++;
            console.log("Duration:", duration, "Sekunden");
        }, 1000);
        console.log("Timer gestartet");
    };

    const stop = () => {
        if (!timerActive) return;
        clearInterval(intervalId);
        timerActive = false;
        console.log("Timer gestoppt bei", duration, "Sekunden");
    };

    const reset = () => {
        duration = 0;
        console.log("Timer zurückgesetzt");
    };

    const getDuration = () => duration;

    return { start, stop, reset, getDuration };
};

export default createTimer;