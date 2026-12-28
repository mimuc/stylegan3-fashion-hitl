import { generatorError } from '../../locales/en';

export const API_ENTRY_POINT = "https://genfashioneeg.medien.ifi.lmu.de/api/"

export const CLIENT_VERSION = __CLIENT_VERSION__;  // set in vite.config.mjs

// Every request tells the version of the client, the server saves it with the data
const fetch = (url, options = {}) =>
    window.fetch(url, { ...options, headers: { ...options.headers, "X-Client-Version": CLIENT_VERSION } });

export const createTask = async (uuid) => {
    console.log("[createTask] Starting task creation for UUID:", uuid);

    const response = await fetch(`${API_ENTRY_POINT}create_task`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ "uuid": uuid }),
    });

    console.log("[createTask] Response status:", response.status);
    console.log("[createTask] Response ok:", response.ok);

    const result = await response.json();
    console.log("[createTask] Response data:", result);
    if (result.status !== "success") {
        alert(generatorError);
        throw new Error(result.message);
    }

    return result;
};

export const saveTextFile = async (uuid, taskId, text) => {
    const response = await fetch(`${API_ENTRY_POINT}save_text`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ "uuid": uuid, "taskId": taskId, "text": text }),
    });

    return response.json();
};

export const skipTask = async (uuid, taskId, duration = null) => {
    try {
        const requestBody = { "uuid": uuid, "taskId": taskId };
        if (duration !== null) {
            requestBody.duration = duration;
        }

        const response = await fetch(`${API_ENTRY_POINT}skip_task`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(requestBody),
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const result = await response.json();

        if (result.status === 'error') {
            throw new Error(result.message);
        }

        return result;
    } catch (error) {
        console.error('Error in skipTask:', error);
        throw error;
    }
};

export const getTaskData = async (uuid, taskId) => {
    const response = await fetch(`${API_ENTRY_POINT}ratings/get`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ "uuid": uuid, "taskId": taskId }),
    });
    return response.json();
};

export const getInitialImages = async (uuid, taskId) => {
    const response = await fetch(`${API_ENTRY_POINT}get_initial_images/`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ "uuid": uuid, "taskId": taskId }),
    });
    return response.json();
};

export const submitRating = async (ratingData) => {

    const response = await fetch(`${API_ENTRY_POINT}ratings/set`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify(ratingData),
    });
    return response.json();
};

export const getTaskImages = async (uuid, taskId, iterationNum) => {
    const response = await fetch(`${API_ENTRY_POINT}image/${uuid}/${taskId}/${iterationNum}`);
    return response.json();
};

export const markSatisfied = async ({ uuid, taskId, iteration, imageIndex, duration, decisionTime }) => {
    const response = await fetch(`${API_ENTRY_POINT}task/mark_satisfied`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ uuid, taskId, iteration, imageIndex, duration, decisionTime }),
    });
    return response.json();
};

export const saveTaskDuration = async (uuid, taskId, duration) => {
    try {
        const response = await fetch(`${API_ENTRY_POINT}duration/set`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ "uuid": uuid, "taskId": taskId, "duration": duration }),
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


// "success" when the image generator is ready, "loading" while it loads the model, "error" if it is offline
export const getGeneratorStatus = async () => {
    try {
        const response = await fetch(`${API_ENTRY_POINT}gen-server/load_model`, { method: "POST" });
        return (await response.json()).status;
    } catch (error) {
        console.error("Error checking the image generator:", error);
        return "error";
    }
};

export const getUUID = async () => {
    // Latent space from the study link: ?space=w or ?space=z (default)
    const space = new URLSearchParams(window.location.search).get("space") || "z";
    // Page that starts the session: study, rate or free
    const mode = window.location.pathname.split("/")[1];
    const response = await fetch(`${API_ENTRY_POINT}uuid?space=${encodeURIComponent(space)}&mode=${mode}`, {
        method: "GET",
        headers: {
            "Content-Type": "application/json",
        },
    });
    const data = await response.json();
    if (data.status !== "success") throw new Error(data.message);
    return data;
};