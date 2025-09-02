import React, { useState, useImperativeHandle, forwardRef, useEffect } from 'react';
import { Button, Typography, Box } from '@mui/material';
import DiscreteSlider from '../DiscreteSlider';
import CheckroomIcon from '@mui/icons-material/Checkroom';
import { ConfirmDialog, DoneDialog, ClickIamSatisfiedDialog } from './Dialogs';
import { buttonSubmitFeedback, buttonConfirmSatisfied } from '../../locales/en';
import { useNavigate } from "react-router-dom";

const ResetAndNotworkInput = forwardRef(({ uuid, setLatestRating, onSubmitRating, onSatisfyChange, tutorial, free, currentIteration, textTaskStatement, isTransition, textSaved, handleSkip, taskId }, ref) => {

    // Get current iteration from URL if not provided as prop
    const urlParams = new URLSearchParams(window.location.search);
    const urlIteration = parseInt(urlParams.get('iteration'), 10) || 0;
    const effectiveIteration = currentIteration !== undefined ? currentIteration : urlIteration;
    const [isMaxIteration, setIsMaxIteration] = useState(false);
    const navigate = useNavigate();

    console.log('[ResetAndNotworkInput] currentIteration prop:', currentIteration);
    console.log('[ResetAndNotworkInput] URL iteration:', urlIteration);
    console.log('[ResetAndNotworkInput] effective iteration:', effectiveIteration);


    const navigateOrSkip = () => {
        if (taskId === 11) {
            setIsMaxIteration(true);
            const currentUuid = new URLSearchParams(window.location.search).get('uuid');
            navigate(`/free?uuid=${currentUuid}&taskid=99&iteration=0`);
            return;
        }
        else {
            handleSkip();
            setIsMaxIteration(false);
        }
    }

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
            {/* <Button
                variant="contained"
                color="white"
                sx={{
                    marginRight: { xs: '10px', sm: '10px', lg: '15px' },
                }}
            >
                Reset

            </Button> */}
            <Button
                variant="contained"
                color="white"
                onClick={navigateOrSkip}
                disabled={isTransition || (effectiveIteration <= 3 && tutorial) || tutorial}
            >
                Skip and go to next task.
            </Button>
        </Box>
    );
});

export default ResetAndNotworkInput;