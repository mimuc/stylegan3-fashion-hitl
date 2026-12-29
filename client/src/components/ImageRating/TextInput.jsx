import React, { useState, useEffect } from 'react';
import { Button, Alert } from '@mui/material';
import { saveTextFile } from './api';
import { describeDress, textDescription } from '../../locales/en';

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
        <section>
            <h2 id="description-label">{textDescription}</h2>
            <div className="rating-box rating-text">
                <textarea aria-labelledby="description-label" placeholder={describeDress} value={text} onChange={handleTextChange} />
                <Button variant={hasUnsavedChanges ? 'contained' : 'outlined'} onClick={saveText} disabled={!hasUnsavedChanges || isSaving}>
                    {isSaving ? 'Saving ...' : hasSaved ? 'Saved' : 'Save'}
                </Button>
            </div>
            {saveStatus === 'error' && <Alert severity="error" sx={{ marginTop: '8px' }}>Error saving text.</Alert>}
        </section>
    );
};

export default TextInput;
