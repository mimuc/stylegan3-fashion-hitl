import React from 'react';
import { Button } from '@mui/material';
import { YourDone } from '../locales/en';

const TaskCompleted = ({ uuid }) => {

    const postMessage = () => {
        window.parent.postMessage(
            { type: "toolDone", uuid: uuid },
            "*"
        );
    }

    return (
        <div className='main completed-page'>
            <div style={{ textAlign: 'center' }}>
                <h2>Completed Tool Test</h2>
                <p>{YourDone}</p>
                <Button
                    variant="contained"
                    color="white"
                    onClick={postMessage}
                >
                    Please click here to continue with the Survey.
                </Button>
            </div>
        </div>
    );
};

export default TaskCompleted;
