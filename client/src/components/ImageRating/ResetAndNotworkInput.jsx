import React, { useState, useImperativeHandle, forwardRef, useEffect } from 'react';
import { Button, Typography, Box } from '@mui/material';
import DiscreteSlider from '../DiscreteSlider';
import CheckroomIcon from '@mui/icons-material/Checkroom';
import { ConfirmDialog, DoneDialog, ClickIamSatisfiedDialog } from './Dialogs';
import { buttonSubmitFeedback, buttonConfirmSatisfied } from '../../locales/en';


const ResetAndNotworkInput = forwardRef(({ uuid, setLatestRating, onSubmitRating, onSatisfyChange, tutorial, free, currentIteration, textTaskStatement, isTransition, textSaved, handleSkip }, ref) => {

    console.log('ResetAndNotworkInput received uuid:', uuid); // Debug log
    console.log('ResetAndNotworkInput currentIteration:', currentIteration); // Debug log

    return (
        <Box sx={{
            display: 'block',
            marginTop: { xs: '2rem', sm: '2rem', lg: '3rem' },
            textAlign: 'center',
            fontSize: 'small',
            padding: { xs: '10px', sm: '10px', lg: '15px' },
            width: '100%',
            maxWidth: { xs: '90vw', sm: '20rem', md: '28rem', lg: '35rem' }

        }}>
            <Button
                variant="contained"
                color="white"
                sx={{
                    marginRight: { xs: '10px', sm: '10px', lg: '15px' },
                }}
            >
                Reset

            </Button>
            <Button
                variant="contained"
                color="white"
                onClick={handleSkip}
            >
                Skip
            </Button>
        </Box>
    );
});

export default ResetAndNotworkInput;