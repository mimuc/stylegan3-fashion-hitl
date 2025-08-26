import React, { useState, useEffect, useRef } from 'react';
import { Button, styled, Box } from '@mui/material';
import { Typography, List, ListItem, ListItemText } from "@mui/material";
import { taskIntro, taskSteps, buttonStartText, welcomeText, welcomeThanks } from "../locales/en";
import { useNavigate } from "react-router-dom";
import ImageDisplay from './ImageRating/ImageDisplay';

const Welcome = ({ debugging }) => {
  const [message, setMessage] = useState("Welcome to the AI-Dress Designer!");
  const messageRef = useRef();

  useEffect(() => {
    messageRef.current = message;
  }, [message]);

  const navigate = useNavigate();

  const handleStart = () => {
    handleDebugTutorial();
  };

  const handleDebugTutorial = () => {
    window.location.href = '/tutorial?uuid=' + new URLSearchParams(window.location.search).get('uuid');
  };

  const handleDebugRating = () => {
    window.location.href = '/rating?uuid=' + new URLSearchParams(window.location.search).get('uuid') + '&taskid=0&iteration=0';
  };

  const handleDebugFree = () => {
    window.location.href = '/free?uuid=' + new URLSearchParams(window.location.search).get('uuid') + '&taskid=99&iteration=0';
  };



  return (
    <Box sx={{
      marginTop: '4rem',
      marginLeft: 0,
      marginRight: 0,
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'flex-start',
      fontSize: 'medium',
      width: '100%',
      maxWidth: '960px',
      textAlign: 'left',
      minHeight: 'calc(100vh - 4rem)',
      padding: { xs: '20px', sm: '30px', lg: '0' },
      paddingTop: '2rem'
    }}>
      <Typography variant="h4" component="h3" sx={{
        marginBottom: '2rem',
        textAlign: 'center',
        fontSize: { xs: '1.5rem', sm: '2rem', lg: '2.125rem' }
      }}>
        {messageRef.current}
      </Typography>
      
      <Box sx={{
        width: '100%',
        maxWidth: '960px',
        margin: '0 auto',
        textAlign: 'justify',
        marginBottom: { xs: '20px', lg: '10px' },
        padding: { xs: '0', lg: '0 20px' }
      }}>
        <Typography 
          style={{ whiteSpace: "pre-line", lineHeight: 1.2 }} 
          variant="body1" 
          component="p" 
          sx={{ 
            mb: 2,
            fontSize: { xs: '0.9rem', sm: '1rem', lg: '14px' }
          }}
        >
          {welcomeText}
        </Typography>
        <Typography variant="body1" component="p" sx={{ 
          mb: 2,
          fontSize: { xs: '0.9rem', sm: '1rem', lg: '14px' }
        }}>
          {welcomeThanks}
        </Typography>
      </Box>

      <Box sx={{
        display: 'flex',
        flexDirection: { xs: 'column', lg: 'row' },
        gap: { xs: '15px', lg: '20px' },
        justifyContent: 'center',
        alignItems: { xs: 'center', lg: 'flex-start' },
        maxWidth: '100%',
        margin: { xs: '20px auto', lg: '10px auto' },
        width: '100%'
      }}>
        <Box sx={{
          width: { xs: '80vw', sm: '350px', lg: '28rem' },
          height: { xs: '80vw', sm: '350px', lg: '28rem' },
          maxWidth: '450px',
          maxHeight: '450px',
          border: '1px solid #eeeeef',
          boxShadow: '0 4px 8px rgba(0, 0, 0, 0.2)',
          backgroundColor: 'white',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          borderRadius: '0.5rem'
        }}>
          <Box
            component="img"
            src="/1.png"
            alt="Example 1"
            sx={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              borderRadius: '0.5rem'
            }}
          />
        </Box>
        
        <Box sx={{
          width: { xs: '80vw', sm: '350px', lg: '28rem' },
          height: { xs: '80vw', sm: '350px', lg: '28rem' },
          maxWidth: '450px',
          maxHeight: '450px',
          border: '1px solid #eeeeef',
          boxShadow: '0 4px 8px rgba(0, 0, 0, 0.2)',
          backgroundColor: 'white',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          borderRadius: '0.5rem'
        }}>
          <Box
            component="img"
            src="/4.png"
            alt="Example 2"
            sx={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              borderRadius: '0.5rem'
            }}
          />
        </Box>
      </Box>
      
      <Button 
        variant="contained" 
        color="white" 
        onClick={handleStart}
        sx={{ 
          marginTop: { xs: '30px', lg: '40px' },
          fontSize: { xs: '0.9rem', sm: '1rem' },
          padding: { xs: '10px 20px', sm: '8px 16px' }
        }}
      >
        {buttonStartText}
      </Button>
      
      {debugging && (
        <Box 
          className="debugBox" 
          sx={{ 
            marginTop: { xs: '3rem', lg: '10rem' },
            padding: { xs: '15px', lg: '20px' },
            width: { xs: '100%', lg: 'auto' },
            maxWidth: '400px'
          }}
        >
          <Typography variant="body1" component="p" sx={{ mb: 2 }}>
            Debugging Enabled
          </Typography>
          <Box sx={{ 
            display: 'flex', 
            flexDirection: 'column', 
            gap: '10px',
            '& button': {
              fontSize: { xs: '0.8rem', sm: '0.875rem' }
            }
          }}>
            <Button variant="contained" color="white" onClick={handleDebugTutorial}>Debug Tutorial</Button>
            <Button variant="contained" color="white" onClick={handleDebugRating}>Debug Rating</Button>
            <Button variant="contained" color="white" onClick={handleDebugFree}>Debug Free Exploration</Button>
          </Box>
        </Box>
      )}
    </Box>
  );
};

export default Welcome;
