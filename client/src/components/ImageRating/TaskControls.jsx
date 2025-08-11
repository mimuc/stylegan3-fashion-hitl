import React from 'react';
import { Button } from '@mui/material';
import DeleteIcon from '@mui/icons-material/Delete';

const TaskControls = ({
    onResetTasks
}) => {
    return (
        <div style={{
            position: 'absolute',
            top: '5rem',
            left: '1rem',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'flex-start'
        }}>
            <div>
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
        </div>
    );
};

export default TaskControls;