import React, { useEffect, useState } from 'react';
import { Box, MenuItem, TextField, Typography } from '@mui/material';
import { getLogs } from './api';
import { BORDER, RED } from '../../theme';

const LEVELS = ['All', 'Warnings and errors'];

const Logs = ({ refresh, onError }) => {
  const [log, setLog] = useState(null);
  const [day, setDay] = useState('');  // empty: newest day
  const [level, setLevel] = useState(LEVELS[0]);
  const [search, setSearch] = useState('');

  useEffect(() => { getLogs(day).then(setLog).catch(onError); }, [day, refresh]);
  if (!log) return null;

  // Lines without a date belong to the entry above, such as the details of an error
  const entries = [];
  log.lines.forEach((line) => {
    if (/^\d{4}-\d{2}-\d{2} /.test(line) || entries.length === 0) entries.push(line);
    else entries[entries.length - 1] += `\n${line}`;
  });
  const isProblem = (entry) => /^\S+ \S+ (WARNING|ERROR|CRITICAL) /.test(entry);
  const shown = entries
    .filter((entry) => (level === LEVELS[0] || isProblem(entry)) && entry.toLowerCase().includes(search.toLowerCase()))
    .reverse();

  return (
    <Box>
      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: '12px', marginBottom: '1rem' }}>
        <TextField select size="small" label="Day" value={log.date || ''} onChange={(e) => setDay(e.target.value)} sx={{ minWidth: 150 }}>
          {log.dates.map((date) => <MenuItem key={date} value={date}>{date}</MenuItem>)}
        </TextField>
        <TextField select size="small" label="Show" value={level} onChange={(e) => setLevel(e.target.value)} sx={{ minWidth: 200 }}>
          {LEVELS.map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
        </TextField>
        <TextField size="small" label="Search" value={search} onChange={(e) => setSearch(e.target.value)} />
      </Box>
      <Typography variant="body2" sx={{ marginBottom: '0.5rem' }}>{shown.length} of {entries.length} entries, newest first</Typography>
      <Box component="pre" sx={{
        margin: 0, padding: '12px', height: '65vh', overflow: 'auto', whiteSpace: 'pre-wrap', wordBreak: 'break-word',
        fontSize: '0.8rem', backgroundColor: 'white', border: `1px solid ${BORDER}`, borderRadius: '14px'
      }}>
        {shown.map((entry, i) => (
          <Box key={shown.length - i} component="span" sx={{ display: 'block', color: isProblem(entry) ? RED : 'inherit' }}>{entry}</Box>
        ))}
      </Box>
    </Box>
  );
};

export default Logs;
