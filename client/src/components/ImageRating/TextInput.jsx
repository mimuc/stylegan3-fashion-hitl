import React, { useState, useEffect } from 'react';
import { Box, TextField, Button, Typography, Alert } from '@mui/material';
import SaveIcon from '@mui/icons-material/Save';
import { saveTextFile } from './api';

const TextInput = ({ uuid, taskId, currentIteration }) => {
    const [text, setText] = useState('');
    const [savedText, setSavedText] = useState('');
    const [isSaving, setIsSaving] = useState(false);
    const [saveStatus, setSaveStatus] = useState(''); // 'success', 'error', or ''

    // Load existing text when component mounts or when uuid/taskId changes
    useEffect(() => {
        if (uuid && taskId !== undefined) {
            loadExistingText();
        }
    }, [uuid, taskId, currentIteration]);

    const loadExistingText = async () => {
        console.log('Loading existing text for:', { uuid, taskId, currentIteration });
        try {
            const url = `/api/load-text/${uuid}/${taskId}/${currentIteration}`;
            console.log('Loading from URL:', url);

            const response = await fetch(url);
            console.log('Load response status:', response.status);

            if (response.ok) {
                const data = await response.json();
                console.log('Loaded data:', data);
                if (data.text) {
                    setText(data.text);
                    setSavedText(data.text);
                    console.log('Text loaded successfully, length:', data.text.length);
                }
            } else {
                console.log('No existing text found or error loading');
            }
        } catch (error) {
            console.error('Error loading text:', error);
        }
    };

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
    };

    const hasUnsavedChanges = text !== savedText;

    return (
        <Box className="ratingImageContainer" sx={{ mb: 2 }}>
            <Typography variant="h6" sx={{ mb: 1 }}>
                Your Design Vision
            </Typography>
            <Box
                className="ratingImageBox"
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
                    placeholder="Please Imagine your dream dress. Describe it here in a few sentences and afterwards hit the save. Then rate the images with the slider like before until you are satisfied with the similarity of the new designed dress to your envisioned dream dress.
                    "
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
