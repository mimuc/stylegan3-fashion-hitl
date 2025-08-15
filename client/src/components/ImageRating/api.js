export const createTask = async (uuid) => {
    const response = await fetch("https://genfashioneeg.medien.ifi.lmu.de/api/create_task", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({"uuid": uuid}),
    });
    return response.json();
};

export const getTaskData = async (uuid, taskId) => {
    const response = await fetch(`https://genfashioneeg.medien.ifi.lmu.de/api/ratings/get`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({"uuid": uuid, "taskId": taskId}),
    });
    return response.json();
};

export const getInitialImages = async (uuid, taskId) => {
    const response = await fetch(`https://genfashioneeg.medien.ifi.lmu.de/api/get_initial_images/`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({"uuid": uuid, "taskId":taskId}),
    });
    return response.json();
};

export const submitRating = async (uuid, ratingData) => {
    const response = await fetch("https://genfashioneeg.medien.ifi.lmu.de/api/ratings/set", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({"uuid": uuid, "ratings":ratingData}),
    });
    return response.json();
};

export const getTaskImages = async (uuid, taskId, iterationNum) => {
    const response = await fetch(`https://genfashioneeg.medien.ifi.lmu.de/api/image/${uuid}/${taskId}/${iterationNum}`);
    return response.json();
};

export const deleteAllTasks = async () => {
    const response = await fetch("https://genfashioneeg.medien.ifi.lmu.de/api/delete_all_taskIDs", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({}),
    });
    return response.json();
};

// Shuffle and rename initial images to 1.png..N.png on the server
export const randomizeInitialImages = async () => {
    const response = await fetch("https://genfashioneeg.medien.ifi.lmu.de/api/initials/randomize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({})
    });
    return response.json();
};

export const sendLSLMarker = async (marker) => {
    try {
        await fetch('https://genfashioneeg.medien.ifi.lmu.de/api/ratings/marker', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ marker: marker }),
        });
        console.log(`Marker sent: ${marker}`);
        return true;
    } catch (error) {
        console.error('Error connecting to marker server:', error);
        return false;
    }
};


export const saveTaskDuration = async (uuid, taskId, duration) => {
    try {
        const response = await fetch(`https://genfashioneeg.medien.ifi.lmu.de/api/duration/set`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({"uuid":uuid, "taskId":taskId, "duration": duration }),
        });

        const data = await response.json();

        if (data.error) {
            throw new Error(data.error);
        }

        return data;
    } catch (error) {
        console.error("Error saving timer duration:", error);
        throw error;
    }
};
