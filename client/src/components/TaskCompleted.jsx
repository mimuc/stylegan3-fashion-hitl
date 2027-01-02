import React from 'react';
import { Button, Box } from '@mui/material';
import { studyDone, studyDoneText, buttonComplete, sessionIdText, standaloneDone, buttonTryAgain, buttonBackToStart } from '../locales/en';
import { getStartPath } from './ImageRating/utils';

const TaskCompleted = ({ uuid, standalone, completionUrl, contacts }) => {

    if (standalone) {
        const mode = `/${window.location.pathname.split('/')[1]}`;
        return (
            <div className='main completed-page'>
                <Box sx={{ textAlign: 'center', marginTop: '4rem', marginLeft: '1rem', marginRight: '1rem' }}>
                    <h1 style={{ fontSize: '1.5em', margin: '0.83em 0' }}>{standaloneDone}</h1>
                    <Box sx={{ display: 'flex', justifyContent: 'center', gap: '20px', marginTop: '3rem' }}>
                        <Button variant="contained" href={getStartPath(mode)}>{buttonTryAgain}</Button>
                        <Button variant="outlined" href={getStartPath('/')}>{buttonBackToStart}</Button>
                    </Box>
                </Box>
            </div>
        );
    }

    return (
        <div className='main completed-page'>
            <Box sx={{ alignSelf: 'stretch', minWidth: 0, textAlign: 'center', margin: '4rem 1rem 0' }}>
                <h1 style={{ fontSize: '1.5em', margin: '0.83em 0' }}>{studyDone}</h1>
                <p>{studyDoneText}</p>
                {completionUrl && <Button variant="contained" href={completionUrl} sx={{ marginTop: '1rem' }}>{buttonComplete}</Button>}
                <p style={{ marginTop: '3rem', overflowWrap: 'anywhere' }}>{sessionIdText}<br />{uuid}</p>
                <p>{contacts?.map(({ name, url }) => <a key={url} href={url} target="_blank" rel="noopener noreferrer" style={{ margin: '0 10px' }}>{name}</a>)}</p>
            </Box>
        </div>
    );
};

export default TaskCompleted;
