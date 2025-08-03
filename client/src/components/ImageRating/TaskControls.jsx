import React from 'react';
import { Button } from '@mui/material';
import CheckroomIcon from '@mui/icons-material/Checkroom';
import DeleteIcon from '@mui/icons-material/Delete';
import { getInitialImageForTaskId } from './utils';

const TaskControls = ({
    taskId,
    onCreateNewTask,
    onResetTasks,
    onToggleInitialImage,
    showInitialImage
}) => {
    return (
        <div style={{
            position: 'absolute',
            top: '10px',
            left: '10px',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'flex-start'
        }}>
            <div style={{ display: 'flex', marginBottom: '10px' }}>
                <Button
                    onClick={onCreateNewTask}
                    variant="contained"
                    color="white"
                    startIcon={<CheckroomIcon />}
                    size="small"
                >
                    I am Satisfied with {taskId}
                </Button>
                <Button
                    onClick={onResetTasks}
                    variant="contained"
                    color="white"
                    startIcon={<DeleteIcon />}
                    size="small"
                    style={{ marginLeft: '10px' }}
                >
                    Delete all tasks
                </Button>
            </div>
            <div style={{ width: '100%', marginTop: '5px', display: 'flex', justifyContent: 'flex-start' }}>
                <Button
                    onClick={onToggleInitialImage}
                    variant="outlined"
                    color='black'
                    size="small"
                    style={{ fontSize: '0.7rem' }}
                >
                    {showInitialImage ? "Hide" : "Unhide"} Target Image
                </Button>
            </div>

            {/* Target Image wird hier eingefügt, direkt unter den Buttons */}
            {showInitialImage && (
                <div style={{ width: '200px', marginTop: '10px' }}>
                    <img
                        src={getInitialImageForTaskId(taskId)[0]}
                        alt={`Initial-Bild für Task ${taskId}`}
                        style={{
                            width: '100%',
                            border: '1px solid #ccc',
                            borderRadius: '4px',
                            padding: '2px',
                            cursor: 'pointer',
                            transition: 'transform 0.3s ease, z-index 0.3s ease',
                            position: 'relative',
                            zIndex: 1
                        }}
                        onMouseEnter={(e) => {
                            e.target.style.transform = 'scale(2) translate(30%, 25%)';
                            e.target.style.zIndex = '1000';
                        }}
                        onMouseLeave={(e) => {
                            e.target.style.transform = 'scale(1) translate(0%, 0%)';
                            e.target.style.zIndex = '1';
                        }}
                        onError={(e) => {
                            console.error("Fehler beim Laden des Initialbildes:", e);
                            e.target.src = getInitialImageForTaskId(taskId)[0] + "?reload=" + new Date().getTime();
                        }}
                    />
                    <div style={{
                        fontSize: '14px',
                        textAlign: 'center',
                        marginTop: '2px',
                        color: '#666'
                    }}>
                        Your Target of Task {taskId}
                    </div>
                </div>
            )}
        </div>
    );
};

export default TaskControls;