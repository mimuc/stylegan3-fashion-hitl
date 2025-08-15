import React, { useState, useEffect, useRef } from 'react';
import { Button, styled } from '@mui/material';
import { Typography, List, ListItem, ListItemText } from "@mui/material";


const Welcome = ({ debugging }) => {
  const [message, setMessage] = useState("Welcome to the AI-Dress Designer!");
  const messageRef = useRef();

  useEffect(() => {
    messageRef.current = message;
  }, [message]);

  const handleStart = () => {
  };

  const handleDebugTutorial = () => {
    window.location.href = '/tutorial?uuid=' + new URLSearchParams(window.location.search).get('uuid');
  };

  const handleDebugRating = () => {
    window.location.href = '/rating?uuid=' + new URLSearchParams(window.location.search).get('uuid');
  };

  return (
    <div className='main'>
        <h1>{messageRef.current}</h1>
        <Typography variant="body1" component="p" sx={{ mb: 2 }}>
        An AI dress designer will be your creative partner in crafting unique dresses, like the examples shown below.
        Starting from an original dress, the AI will imagine a range of enhanced designs. Your role is to guide its
        creativity by using a slider to rate how good each enhanced design is compared to the original, helping the AI
        refine its ideas step by step.
      </Typography>

        <List component="ol" sx={{ listStyleType: "decimal", pl: 4 }}>
          <ListItem component="li" sx={{ display: "list-item" }}>
            <ListItemText primary="Look at the original and the enhanced dress side by side." />
          </ListItem>
          <ListItem component="li" sx={{ display: "list-item" }}>
            <ListItemText primary="Use the slider to rate how well the enhanced design matches or improves on the original." />
          </ListItem>
          <ListItem component="li" sx={{ display: "list-item" }}>
            <ListItemText primary="The AI will take your feedback, adjust the design, and present you with a new version." />
          </ListItem>
          <ListItem component="li" sx={{ display: "list-item" }}>
            <ListItemText primary="Watch the dress evolve through several iterations until it meets your vision." />
          </ListItem>
          <ListItem component="li" sx={{ display: "list-item" }}>
            <ListItemText primary="When you are happy with the result, click “I’m satisfied” to finish that dress." />
          </ListItem>
        </List>
        <Button variant="contained" color="white" onClick={handleStart}>Start</Button>
        

        {debugging && <div style={{ marginTop: '10rem' }}>
          <p>Debugging is enabled</p>
          <Button variant="contained" color="white" onClick={handleDebugTutorial}>Debug Tutorial</Button><br/>
          <Button variant="contained" color="white" onClick={handleDebugRating}>Debug Rating</Button>
        </div>}
    </div>
  );
};

export default Welcome;
