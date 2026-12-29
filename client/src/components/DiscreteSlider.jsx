import React from 'react';
import Slider from '@mui/material/Slider';
import Box from '@mui/material/Box';
import { Typography } from '@mui/material';
import { styled } from '@mui/material/styles';
import { RED } from '../theme';

export const TinyText = styled(Typography)({
  fontSize: '0.9rem',
  color: '#666666',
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
        step={step}
        track={false}
        sx={{ color: '#999999', '& .MuiSlider-rail': { opacity: 1 }, '& .MuiSlider-thumb': { color: RED }, '&.Mui-disabled .MuiSlider-thumb': { color: '#999999' } }}
        {...rest}
      />
      <Box sx={{ 
        position: 'relative', 
        display: 'flex', 
        alignItems: 'center',
        height: '1.4rem'
      }}>
        <TinyText sx={{ position: 'absolute', left: '-10px' }}>Very different</TinyText>
        <TinyText sx={{ position: 'absolute', left: '50%', transform: 'translateX(-50%)' }}>Pretty similar</TinyText>
        <TinyText sx={{ position: 'absolute', right: '-10px' }}>Almost identical</TinyText>
      </Box>
    </Box>
  );
}
