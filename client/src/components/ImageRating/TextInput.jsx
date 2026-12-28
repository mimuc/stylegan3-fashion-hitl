import React, { useState, useEffect } from 'react';
import { Box, TextField, Button, Typography, Alert } from '@mui/material';
import SaveIcon from '@mui/icons-material/Save';
import { saveTextFile } from './api';
import { describeDress } from '../../locales/en';

const TextInput = ({ uuid, taskId, currentIteration, onSavedChange }) => {
    const [text, setText] = useState('');
    const [savedText, setSavedText] = useState('');
    const [isSaving, setIsSaving] = useState(false);
    const [saveStatus, setSaveStatus] = useState('');
    const [hasSaved, setHasSaved] = useState(false);

    useEffect(() => {
        if (uuid && taskId !== undefined) {
            console.log('Error loading uuid and task')
        }

        setHasSaved(false);
        if (onSavedChange) onSavedChange(false);
    }, [uuid, taskId, currentIteration]);

    const saveText = async () => {
        if (!uuid || taskId === undefined) {
            console.error('Missing required data:', { uuid, taskId });
            setSaveStatus('error');
            return;
        }

        if (!text.trim()) {
            console.error('No text to save');
            setSaveStatus('error');
            return;
        }

        console.log('Saving text with data:', { uuid, taskId, textLength: text.length });
        setIsSaving(true);
        setSaveStatus('');

        try {
            const responseData = await saveTextFile(uuid, taskId, text);
            console.log('Response data:', responseData);

            if (responseData.status === 'success') {
                setHasSaved(true);
                if (onSavedChange) onSavedChange(true);
                setSavedText(text);
                setSaveStatus('success');
                console.log('Text saved successfully');
            } else {
                setSaveStatus('error');
                console.error('Failed to save text:', responseData);
            }
        } catch (error) {
            setSaveStatus('error');
            console.error('Error saving text:', error);
        } finally {
            setIsSaving(false);
            // Clear status after 3 seconds
            setTimeout(() => setSaveStatus(''), 3000);
        }
    };

    const handleTextChange = (event) => {
        setText(event.target.value);
        setHasSaved(false);
        if (onSavedChange) onSavedChange(false);
    };

    const hasUnsavedChanges = text !== savedText;

    return (
        <Box sx={{
            width: { xs: '90vw', sm: '20rem', md: '28rem', lg: '35rem' },
            maxWidth: { xs: '100%', sm: '20rem', md: '28rem', lg: '35rem' },
            fontSize: 'small',
            marginBottom: 2,
            display: 'flex',
            flexDirection: 'column',
        }}>
            <Typography variant="h6" component="h2" id="description-label" sx={{
                mb: { xs: 1, sm: 0.5, md: 0.75, lg: 1 },
                fontSize: { xs: '1rem', sm: '0.9rem', md: '1rem', lg: '1.25rem' },
                textAlign: 'left',
                fontFamily: 'Arial, sans-serif',
                fontWeight: 'bold'
            }}>
                Your Design Vision
            </Typography>
            <Box sx={{
                width: { xs: '90vw', sm: '20rem', md: '28rem', lg: '35rem' },
                height: { xs: 'auto', sm: '20rem', md: '28rem', lg: '35rem' },
                maxWidth: { xs: '100%', sm: '20rem', md: '28rem', lg: '35rem' },
                borderRadius: '0.5rem',
                border: '1px solid #e8e8eeff',
                boxShadow: '0 4px 8px rgba(0, 0, 0, 0.2)',
                backgroundColor: '#f7f7f7ff',
                display: 'flex',
                flexDirection: 'column',
                gap: 2,
                p: 2
            }}>
                <TextField
                    multiline
                    rows={8}
                    fullWidth
                    variant="outlined"
                    placeholder={describeDress}
                    slotProps={{ htmlInput: { 'aria-labelledby': 'description-label' } }}
                    value={text}
                    onChange={handleTextChange}
                    sx={{
                        backgroundColor: 'white',
                        '& .MuiOutlinedInput-root': {
                            '& fieldset': {
                                borderColor: hasUnsavedChanges ? '#ff9800' : '#ccc',
                            },
                        },
                        '& .MuiInputBase-input': {
                            fontSize: { xs: '0.9rem', sm: '1rem' }
                        }
                    }}
                />

                {saveStatus === 'success' && (
                    <Alert severity="success" sx={{
                        py: 0.5,
                        fontSize: { xs: '0.8rem', sm: '0.875rem' }
                    }}>
                        Text saved successfully!
                    </Alert>
                )}

                {saveStatus === 'error' && (
                    <Alert severity="error" sx={{
                        py: 0.5,
                        fontSize: { xs: '0.8rem', sm: '0.875rem' }
                    }}>
                        Error saving text.
                    </Alert>
                )}

                <Box sx={{
                    display: 'flex',
                    justifyContent: 'center',
                    alignItems: 'center'
                }}>
                    <Button
                        variant="contained"
                        startIcon={<SaveIcon />}
                        onClick={saveText}
                        disabled={!hasUnsavedChanges || isSaving}
                        sx={{
                            backgroundColor: hasUnsavedChanges ? '#33a08fff' : '#757578ff',
                            '&:hover': {
                                backgroundColor: hasUnsavedChanges ? '#2e8f7f' : '#757578ff',
                            },
                            fontSize: { xs: '0.8rem', sm: '0.875rem' },
                            padding: { xs: '8px 16px', sm: '6px 16px' }
                        }}
                    >
                        {isSaving ? 'Saving.....' : 'Save'}
                    </Button>
                </Box>
            </Box>
        </Box>
    );
};

export default TextInput;
