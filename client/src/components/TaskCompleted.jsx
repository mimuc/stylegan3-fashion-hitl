import React from 'react';
import { Button, Box } from '@mui/material';
import { YourDone, completeInstruction, standaloneDone, buttonTryAgain, buttonBackToStart } from '../locales/en';
import { getStartPath } from './ImageRating/utils';

const TaskCompleted = ({ uuid, standalone }) => {

    const postMessage = () => {
        window.parent.postMessage(
            { type: "toolDone", uuid: uuid },
            "*"
        );
    }

    if (standalone) {
        const mode = `/${window.location.pathname.split('/')[1]}`;
        return (
            <div className='main completed-page'>
                <Box sx={{ textAlign: 'center', marginTop: '4rem', marginLeft: '1rem', marginRight: '1rem' }}>
                    <h1 style={{ fontSize: '1.5em', margin: '0.83em 0' }}>{standaloneDone}</h1>
                    <Box sx={{ display: 'flex', justifyContent: 'center', gap: '20px', marginTop: '3rem' }}>
                        <Button variant="contained" color="white" href={getStartPath(mode)}>{buttonTryAgain}</Button>
                        <Button variant="contained" color="white" href={getStartPath('/')}>{buttonBackToStart}</Button>
                    </Box>
                </Box>
            </div>
        );
    }

    return (
        <div className='main completed-page'>
            <div style={{ textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', marginTop: '4rem', marginLeft: '1rem', marginRight: '1rem' }}>
                <h1 style={{ fontSize: '1.5em', margin: '0.83em 0' }}>Completed Tool Test</h1>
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
