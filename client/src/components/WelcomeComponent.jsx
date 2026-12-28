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
    navigate('/study/tutorial?uuid=' + new URLSearchParams(window.location.search).get('uuid') + '&taskid=-1&iteration=0');
  };

  const handleDebugTutorial = () => {
    window.location.href = '/study/tutorial?uuid=' + new URLSearchParams(window.location.search).get('uuid') + '&taskid=0&iteration=0';
  };

  const handleDebugRating = () => {
    window.location.href = '/study/rating?uuid=' + new URLSearchParams(window.location.search).get('uuid') + '&taskid=0&iteration=0';
  };

  const handleDebugFree = () => {
    window.location.href = '/study/free?uuid=' + new URLSearchParams(window.location.search).get('uuid') + '&taskid=99&iteration=0';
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
      fontSize: 'small',
      width: '100%',
      maxWidth: '960px',
      textAlign: 'left',
      minHeight: { xs: 'auto', sm: 'auto', lg: 'calc(100vh - 4rem)' },
      padding: { xs: '15px', sm: '20px', lg: '0' },
      paddingTop: { xs: '3.5rem', sm: '3.5rem', lg: '3.5rem' }
    }}>
      <Typography variant="h3" component="h3" sx={{
        marginBottom: { xs: '1rem', sm: '1.5rem', lg: '2rem' },
        textAlign: 'center',
        fontSize: { xs: '1.2rem', sm: '1.5rem', lg: '2.125rem' },
        fontFamily: 'Arial, sans-serif',
        fontWeight: 'bold'
      }}>
        Welcome to AI-Dress Designer!
      </Typography>

      <Box sx={{
        width: { xs: '100%', sm: '80%', lg: '97%' },
        maxWidth: '960px',
        margin: '0 auto',
        textAlign: 'justify',
        marginBottom: { xs: '15px', sm: '15px', lg: '20px' },
        padding: { xs: '0', sm: '0', lg: '0 20px' }
      }}>
        <Typography
          style={{ whiteSpace: "pre-line", lineHeight: 1.2 }}
          variant="body1"
          component="p"
          sx={{
            mb: { xs: 1, sm: 1.5, lg: 2 },
            fontSize: { xs: '0.8rem', sm: '0.9rem', lg: '1rem' }
          }}
        >
          {welcomeText}
        </Typography>
        <Typography variant="body1" component="p" sx={{
          mb: { xs: 1, sm: 1.5, lg: 2 },
          fontSize: { xs: '0.8rem', sm: '0.9rem', lg: '1rem' }
        }}>
          {welcomeThanks}
        </Typography>
      </Box>

      <Box sx={{
        display: 'flex',
        flexDirection: { xs: 'column', sm: 'row', md: 'row', lg: 'row' },
        gap: { xs: '12px', sm: '15px', lg: '20px' },
        justifyContent: 'center',
        alignItems: { xs: 'center', sm: 'flex-start', lg: 'flex-start' },
        maxWidth: '960px',
        margin: { xs: '15px auto', sm: '15px auto', lg: '20px auto' },
        width: { xs: '100%', sm: '90%', lg: '100%' }
      }}>
        <Box sx={{
          width: { xs: 'calc(100% - 12px)', sm: 'calc(45% - 7.5px)', lg: '450px' },
          height: { xs: 'calc(100vw - 12px)', sm: 'calc(45% - 7.5px)', lg: '450px' },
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
          width: { xs: 'calc(100% - 12px)', sm: 'calc(45% - 7.5px)', lg: '450px' },
          height: { xs: 'calc(100vw - 12px)', sm: 'calc(45% - 7.5px)', lg: '450px' },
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
          marginTop: { xs: '20px', sm: '25px', lg: '40px' },
          fontSize: { xs: '0.8rem', sm: '0.9rem', lg: '1rem' },
          padding: { xs: '8px 16px', sm: '10px 20px', lg: '8px 16px' }
        }}
      >
        {buttonStartText}
      </Button>

      {debugging && (
        <Box
          className="debugBox"
          sx={{
            marginTop: { xs: '2rem', sm: '2.5rem', lg: '10rem' },
            padding: { xs: '12px', sm: '15px', lg: '20px' },
            width: { xs: '100%', sm: 'auto', lg: 'auto' },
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
