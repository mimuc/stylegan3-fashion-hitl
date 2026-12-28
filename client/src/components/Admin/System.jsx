import React, { useState } from 'react';
import { Box, Button, Typography } from '@mui/material';
import { CLIENT_VERSION, getGeneratorStatus } from '../ImageRating/api';
import { Card } from './Charts';

const MIN_FREE_GB = 20;
const freeGb = (system) => system.disk.free / 1e9;

export const generatorState = ({ generator }) => (!generator.reachable ? 'offline' : generator.model_loaded ? 'ready' : 'no model loaded');

export const diskWarning = (system) => (freeGb(system) < MIN_FREE_GB
  ? `Only ${freeGb(system).toFixed(1)} GB of disk space are left on the server. New sessions cannot be saved when it is full.` : '');

const System = ({ system, onRefresh }) => {
  const [message, setMessage] = useState('');
  const { generator, disk } = system;

  const load = async () => {
    setMessage('Loading the model ...');
    const status = await getGeneratorStatus();
    setMessage({ success: 'The model is loaded.', loading: 'The model is being loaded, this can take a moment.' }[status] || 'The generator could not be reached or could not load the model.');
    onRefresh();
  };

  return (
    <Box sx={{ display: 'grid', gap: '16px', gridTemplateColumns: { xs: '1fr', md: 'repeat(3, 1fr)' } }}>
      <Card title="Generator">
        <Typography>State: <strong>{generatorState(system)}</strong></Typography>
        <Typography variant="body2" sx={{ overflowWrap: 'anywhere' }}>{generator.model || generator.message}</Typography>
        {generator.reachable && !generator.model_loaded && <Button variant="contained" color="white" onClick={load} sx={{ marginTop: '12px' }}>Load model</Button>}
        {message && <Typography variant="body2" role="status" sx={{ marginTop: '8px' }}>{message}</Typography>}
      </Card>
      <Card title="Versions">
        <Typography>Client: {CLIENT_VERSION}</Typography>
        <Typography>Server: {system.server_version}</Typography>
        <Typography>Generator: {generator.version || 'unknown'}</Typography>
      </Card>
      <Card title="Disk space">
        <Typography><strong>{freeGb(system).toFixed(1)} GB</strong> free of {(disk.total / 1e9).toFixed(0)} GB</Typography>
        <Typography variant="body2">A warning appears below {MIN_FREE_GB} GB.</Typography>
      </Card>
    </Box>
  );
};

export default System;
