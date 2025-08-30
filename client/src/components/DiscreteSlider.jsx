import React from 'react';
import Slider from '@mui/material/Slider';
import Box from '@mui/material/Box';
import { Typography } from '@mui/material';
import { styled } from '@mui/material/styles';
import { textRatingAgree, textRatingDisagree } from '../locales/en';

export const TinyText = styled(Typography)({
  fontSize: '0.8rem',
  opacity: 0.38,
  fontWeight: 500,
  letterSpacing: 0.2,
});

export default function DiscreteSlider({
  value,
  onChange,
  min = 0,
  max = 100,
  step = 1,
  ...rest
}) {
  return (
    <Box>
      <Slider
        value={value}
        onChange={(_, newValue) => onChange?.(newValue)}
        min={min}
        max={max}
        color='light-gray'
        step={step}
        track={false}
        {...rest}
      />
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <TinyText>{textRatingDisagree}</TinyText>
        <TinyText>{textRatingAgree}</TinyText>
        <TinyText>{textRatingDisagree}</TinyText>
        <TinyText>{textRatingDisagree}</TinyText>
        <TinyText>{textRatingAgree}</TinyText>
      </Box>
    </Box>
  );
}
