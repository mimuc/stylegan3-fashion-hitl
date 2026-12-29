import React from 'react';
import ImageRatingComponent from './ImageRatingComponent';
import { taskSteps2 } from '../locales/en';

const Tutorial = ({ uuid, debugging }) => (
  <ImageRatingComponent
    uuid={uuid}
    timer={false}
    debugging={debugging}
    tutorial={true}
    title="Tutorial"
    lead={<ol>{taskSteps2.map((step) => <li key={step}>{step}</li>)}</ol>}
  />
);

export default Tutorial;
