import React, { useState } from 'react';
import Slider from '@mui/material/Slider';
import Box from '@mui/material/Box';
import { Typography } from '@mui/material';
import { styled } from '@mui/material/styles';
import {textRatingAgree, textRatingDisagree} from '../locales/en';

export const TinyText = styled(Typography)({
  fontSize: '0.8rem',
  opacity: 0.38,
  fontWeight: 500,
  letterSpacing: 0.2,
});


export default function DiscreteSlider({ onChange }) {
  const [sliderValue, setSliderValue] = useState(30);

  const handleChange = (event, newValue) => {
    setSliderValue(newValue);
    if (onChange) onChange(newValue); 
  };

  return (
    <Box>
      <Slider
        value={sliderValue}
        track={false}
        onChange={handleChange}
        color='light-gray'
        defaultValue={50}
        step={1}
        // marks={[
        //   { value: 0, label: textRatingDisagree },
        //   { value: 100, label: textRatingAgree }
        // ]}
        min={0}
        max={100}
      />
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        <TinyText>{textRatingDisagree}</TinyText>
        <TinyText>{textRatingAgree}</TinyText>
      </Box>
    </Box>
  );
}