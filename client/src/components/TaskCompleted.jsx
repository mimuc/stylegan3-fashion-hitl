import React, { useState, useEffect, useRef } from 'react';
import { Button } from '@mui/material';
import ImageRatingComponent from './ImageRatingComponent';
import { useNavigate } from "react-router-dom";
import { YourDone } from '../locales/en';

const TaskCompleted = () => {


    return (
        <div className='main completed-page'>

            <h2>You're Done</h2>
            <p>{YourDone}</p>
        </div>
    );
};

export default TaskCompleted;
