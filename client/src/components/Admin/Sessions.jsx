import React from 'react';
import { Box, Link, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { formatTime, PAGES } from './format';
import { BORDER } from '../../theme';

const COLUMNS = ['Start', 'Page', 'Space', 'Result', 'Tasks', 'Iterations', 'Ratings', 'Last activity', 'Client', 'Server', 'Generator', 'Mark'];

const Sessions = ({ sessions, onOpen }) => (
  <Box>
    <Typography variant="body2" sx={{ marginBottom: '0.5rem' }}>
      {sessions.length} sessions, newest first. Choose the result &quot;not started&quot; to see sessions without any rating.
    </Typography>
    <Box sx={{ overflow: 'auto', backgroundColor: 'white', border: `1px solid ${BORDER}`, borderRadius: '14px' }}>
      <Table size="small">
        <TableHead><TableRow>{COLUMNS.map((c) => <TableCell key={c}>{c}</TableCell>)}</TableRow></TableHead>
        <TableBody>
          {sessions.map((s) => (
            <TableRow key={s.uuid} hover sx={{ opacity: s.mark ? 0.55 : 1 }}>
              <TableCell sx={{ whiteSpace: 'nowrap' }}>
                <Link component="button" type="button" onClick={() => onOpen(s.uuid)} title={s.uuid}>{formatTime(s.started)}</Link>
              </TableCell>
              <TableCell sx={{ whiteSpace: 'nowrap' }}>{PAGES[s.page] || s.page}</TableCell>
              <TableCell>{s.latent_space}</TableCell>
              <TableCell>{s.result}</TableCell>
              <TableCell sx={{ whiteSpace: 'nowrap' }}>{s.tasks_done} of {s.tasks_expected}</TableCell>
              <TableCell>{s.iterations}</TableCell>
              <TableCell>{s.ratings}</TableCell>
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

export default Sessions;
