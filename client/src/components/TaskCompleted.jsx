import React from 'react';
import { Button } from '@mui/material';
import ImageRatingComponent from './ImageRatingComponent';
import { useNavigate } from "react-router-dom";
import { YourDone } from '../locales/en';

const TaskCompleted = ({ uuid }) => {

    const surveyUrlHardCoded = `https://migroup.qualtrics.com/jfe/form/SV_bHt4P2w4NvrhZ0a?uuid=${uuid}`;
    const surveyUrl = `${process.env.REACT_APP_QUALTRICS_SURVEY_URL}?uuid=${uuid}`;

    return (
        <div className='main completed-page'>
            <div style={{ alignContent: 'center' }}>
                <h2>Final Step of the Study</h2>
                <p>{YourDone}</p>
                {/* <div>
                    <iframe
                        src={surveyUrlHardCoded}
                        title="Qualtrics Survey"
                        width="1000px"
                        height="600px"
                        frameBorder="0"
                    ></iframe>
                </div> */}
            </div>
        </div>
    );
};

export default TaskCompleted;