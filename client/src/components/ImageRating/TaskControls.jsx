import React from 'react';
import { Button, Typography } from '@mui/material';
import DeleteIcon from '@mui/icons-material/Delete';

const TaskControls = ({
    onResetTasks
}) => {
    return (
        <div id='taskControls'>
            <Typography variant="body1" component="p" sx={{ mb: 2 }}>
                Debugging Enabled
            </Typography>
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
    );
};

export default TaskControls;