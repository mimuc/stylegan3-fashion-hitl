import React from 'react';
import { Typography } from '@mui/material';
import { Box } from "@mui/material";

const TaskControls = ({
    taskId,
    uuid,
}) => {
    return (
        <Box className="debugBox" id='taskControls'>
            <Typography variant="body1" component="p" sx={{ mb: 2 }}>
                Debugging Enabled (Task: {taskId})
                UUID: {uuid}
            </Typography>
        </Box>
    );
};

export default TaskControls;