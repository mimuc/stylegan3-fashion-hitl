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
        <Box className="ratingImageContainer" sx={{ mb: 2
            
         }}>
            <Typography variant="h6" sx={{ mb: 1 }}>
                Your Design Vision
            </Typography>
            <Box
                className="textContainerBox"
                sx={{
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 2,
                    p: 2,
                    backgroundColor: '#f5f5f5',
                    borderRadius: 1
                }}
            >
                <TextField
                    multiline
                    rows={8}
                    fullWidth
                    variant="outlined"
                    placeholder={describeDress}
                    value={text}
                    onChange={handleTextChange}
                    sx={{
                        backgroundColor: 'white',
                        '& .MuiOutlinedInput-root': {
                            '& fieldset': {
                                borderColor: hasUnsavedChanges ? '#ff9800' : '#ccc',
                            },
                        },
                    }}
                />

                {saveStatus === 'success' && (
                    <Alert severity="success" sx={{ py: 0.5 }}>
                        Text saved successfully!
                    </Alert>
                )}

                {saveStatus === 'error' && (
                    <Alert severity="error" sx={{ py: 0.5 }}>
                        Error saving text.
                    </Alert>
                )}

                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>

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
