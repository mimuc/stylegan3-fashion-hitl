import React, { useState } from 'react';
import { Alert, Box, Link, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography } from '@mui/material';
import { formatTime, PAGES } from './format';
import { BORDER } from '../../theme';

const COLUMNS = ['Start', 'Page', 'Prolific ID', 'Space', 'Result', 'Tasks', 'Iterations', 'Ratings', 'Questions', 'Last activity', 'Client', 'Server', 'Generator', 'Mark'];

const Sessions = ({ sessions, onOpen }) => {
  const [search, setSearch] = useState('');
  const searched = search.trim().toLowerCase();
  const found = sessions.filter((s) => [s.prolific_id, s.uuid].some((id) => id.toLowerCase().includes(searched)));
  const repeated = new Set(sessions.filter((s) => s.same_person.length).map((s) => s.prolific_id.toLowerCase())).size;
  return (
    <Box>
      {repeated > 0 && (
        <Alert severity="warning" sx={{ marginBottom: '1rem' }}>
          {repeated === 1 ? 'One Prolific ID has' : `${repeated} Prolific IDs have`} several sessions. Mark the ones that should not count as &quot;exclude&quot;.
        </Alert>
      )}
      <TextField size="small" type="search" label="Search for a Prolific ID or session ID" value={search} onChange={(e) => setSearch(e.target.value)} sx={{ width: 360, maxWidth: '100%', marginBottom: '1rem' }} />
      <Typography variant="body2" sx={{ marginBottom: '0.5rem' }}>
        {found.length} sessions, newest first. Choose the result &quot;not started&quot; to see sessions without any rating.
      </Typography>
      <Box sx={{ overflow: 'auto', backgroundColor: 'white', border: `1px solid ${BORDER}`, borderRadius: '14px' }}>
        <Table size="small">
          <TableHead><TableRow>{COLUMNS.map((c) => <TableCell key={c}>{c}</TableCell>)}</TableRow></TableHead>
          <TableBody>
            {found.map((s) => (
              <TableRow key={s.uuid} hover sx={{ opacity: s.mark ? 0.55 : 1 }}>
                <TableCell sx={{ whiteSpace: 'nowrap' }}>
                  <Link component="button" type="button" onClick={() => onOpen(s.uuid)} title={s.uuid}>{formatTime(s.started)}</Link>
                </TableCell>
                <TableCell sx={{ whiteSpace: 'nowrap' }}>{PAGES[s.page] || s.page}{s.study && ` (${s.study})`}</TableCell>
                <TableCell sx={{ whiteSpace: 'nowrap' }}>{s.prolific_id || '–'}{s.same_person.length > 0 && <strong> ({s.same_person.length + 1} sessions)</strong>}</TableCell>
                <TableCell>{s.latent_space}</TableCell>
                <TableCell>{s.result}</TableCell>
                <TableCell sx={{ whiteSpace: 'nowrap' }}>{s.tasks_done} of {s.tasks_expected}</TableCell>
                <TableCell>{s.iterations}</TableCell>
                <TableCell>{s.ratings}</TableCell>
                <TableCell>{s.answers_done ? `${s.answers_done} of ${s.answers_expected}` : '–'}</TableCell>
                <TableCell sx={{ whiteSpace: 'nowrap' }}>{formatTime(s.last_activity)}</TableCell>
                {['client_version', 'server_version', 'gen_version'].map((key) => <TableCell key={key}>{s.versions[key].join(', ') || '–'}</TableCell>)}
                <TableCell title={s.note}>{[s.mark, s.note && 'note'].filter(Boolean).join(', ')}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Box>
    </Box>
  );
};

export default Sessions;
