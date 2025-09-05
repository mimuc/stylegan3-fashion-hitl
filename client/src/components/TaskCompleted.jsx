import React from 'react';
import { Button, Box } from '@mui/material';
import { YourDone, completeInstruction } from '../locales/en';

const TaskCompleted = ({ uuid }) => {

    const postMessage = () => {
        window.parent.postMessage(
            { type: "toolDone", uuid: uuid },
            "*"
        );
    }

    return (
        <div className='main completed-page'>
            <div style={{ textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', marginTop: '4rem', marginLeft: '1rem', marginRight: '1rem' }}>
                <h2>Completed Tool Test</h2>
                <p>{YourDone}</p>
                <Button
                    variant="contained"
                    color="white"
                    onClick={postMessage}
                    style={{ marginTop: '3rem', marginBottom: '3rem', color: 'black', backgroundColor: 'white' }}
                >
                    Please click here to activate the survey and continue.
                </Button>
                <Box sx={{ lineHeight: '1.2' }} style={{ fontSize: '0.99rem', paddingLeft: '2rem', textAlign: 'center', width: '38rem', marginLeft: 'auto', marginRight: 'auto' }}>
                    <p>{completeInstruction}</p>
                </Box>
            </div>
        </div>
    );
};

export default TaskCompleted;
