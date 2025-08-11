import React, { useState } from 'react';
import Slider from '@mui/material/Slider';

export default function DiscreteSlider({ onChange }) {
  const [sliderValue, setSliderValue] = useState(30);

  const handleChange = (event, newValue) => {
    setSliderValue(newValue);
    if (onChange) onChange(newValue); // Wert an Parent-Komponente weitergeben
  };

  return (
    <Slider
      value={sliderValue}
      track={false}
      onChange={handleChange}
      // color='light-gray'
      defaultValue={50}
      step={1}
      marks={[
        { value: 0, label: 'Strongly Disagree' },
        { value: 100, label: 'Strongly Agree' }
      ]}
      min={0}
      max={100}
    />
  );
}