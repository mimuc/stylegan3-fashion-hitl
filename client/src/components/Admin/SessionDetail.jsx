import React, { useEffect, useState } from 'react';
import { Alert, Box, Button, MenuItem, TextField, Typography } from '@mui/material';
import { getSession, imageUrl, setMark, targetUrl, zipUrl } from './api';
import { ChartCard, XYChart } from './Charts';
import { formatDuration, formatTime, PAGES } from './format';
import { BORDER, INK_SECONDARY, RED } from '../../theme';

const Picture = ({ src, href, alt, children, final }) => (
  <Box sx={{ width: 112, fontSize: '0.75rem', textAlign: 'center' }}>
    <a href={href || src} target="_blank" rel="noreferrer">
      <img src={src} alt={alt} loading="lazy" width={112} height={112} style={{ objectFit: 'cover', borderRadius: 6, boxSizing: 'border-box', border: final ? `4px solid ${RED}` : `1px solid ${BORDER}` }} />
    </a>
    {children}
  </Box>
);

const Mark = ({ session, onError }) => {
  const [mark, setMarkValue] = useState(session.mark);
  const [note, setNote] = useState(session.note);
  const [saved, setSaved] = useState({ mark: session.mark, note: session.note });
  const changed = mark !== saved.mark || note !== saved.note;
  const save = () => setMark(session.uuid, mark, note).then((data) => { setSaved({ mark: data.mark, note: data.note }); setNote(data.note); }).catch(onError);
  return (
    <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: '12px', alignItems: 'center' }}>
      <TextField select size="small" label="Mark" value={mark} onChange={(e) => setMarkValue(e.target.value)} sx={{ minWidth: 130 }} slotProps={{ inputLabel: { shrink: true }, select: { displayEmpty: true } }}>
        <MenuItem value="">none</MenuItem>
        <MenuItem value="test">test</MenuItem>
        <MenuItem value="exclude">exclude</MenuItem>
      </TextField>
      <TextField size="small" label="Note" value={note} onChange={(e) => setNote(e.target.value)} sx={{ width: 360, maxWidth: '100%' }} />
      <Button variant="outlined" disabled={!changed} onClick={save}>{changed ? 'Save' : 'Saved'}</Button>
    </Box>
  );
};

const SessionDetail = ({ uuid, onBack, onError }) => {
  const [session, setSession] = useState(null);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => {
    getSession(uuid).then((data) => setSession(data.session)).catch((e) => (e.status === 404 ? setNotFound(true) : onError(e)));
  }, [uuid]);

  return (
    <Box sx={{ display: 'grid', gap: '16px' }}>
      <Box sx={{ display: 'flex', gap: '12px' }}>
        <Button variant="outlined" onClick={onBack}>Back to the list</Button>
        {session && <Button variant="outlined" href={zipUrl(uuid)}>Download as ZIP</Button>}
      </Box>
      {notFound && <Alert severity="error">This session does not exist.</Alert>}
      {session && (
        <>
          <Typography variant="body2" component="div" sx={{ lineHeight: 1.8 }}>
            <strong>{PAGES[session.page] || session.page}, {session.result}</strong><br />
            {formatTime(session.started)} to {formatTime(session.last_activity)}, {session.latent_space}-space<br />
            Session {session.uuid}<br />
            Versions: client {session.versions.client_version.join(', ') || '–'}, server {session.versions.server_version.join(', ') || '–'}, generator {session.versions.gen_version.join(', ') || '–'}
          </Typography>
          <Mark session={session} onError={onError} />
          {session.tasks.map((task) => (
            <Box key={task.id} component="section" sx={{ backgroundColor: 'white', border: `1px solid ${BORDER}`, borderRadius: '14px', padding: '16px' }}>
              <Typography component="h2" sx={{ fontWeight: 'bold' }}>Task {task.id}: {task.result}</Typography>
              <Typography variant="body2" sx={{ marginBottom: '12px' }}>
                {task.iterations} iterations, {task.ratings} ratings, duration {formatDuration(task.duration_ms)}
              </Typography>
              <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '240px minmax(0, 520px)' }, gap: '16px', marginBottom: '16px' }}>
                {task.type === 'A'
                  ? <Box><Typography variant="body2">Target</Typography>{task.target && <Picture src={targetUrl(task.target)} href={imageUrl(uuid, `task${task.id}_target.png`, true)} alt="Target dress">{task.target}</Picture>}</Box>
                  : <Box><Typography variant="body2">Description</Typography><Typography sx={{ overflowWrap: 'anywhere' }}>{task.description || '–'}</Typography></Box>}
                {task.mean_ratings.length > 1 && (
                  <ChartCard title="Mean rating per iteration" series={[{ key: 'mean' }]} columns={['Iteration', 'Mean rating']} rows={task.mean_ratings.map((r) => [r.iteration, r.mean.toFixed(1)])}>
                    <XYChart type="line" data={task.mean_ratings} xKey="iteration" xLabel="Iteration" xTitle={(i) => `Iteration ${i}`} max={100} format={(v) => v.toFixed(1)}
                      series={[{ key: 'mean', name: 'mean rating', color: RED }]} />
                  </ChartCard>
                )}
              </Box>
              {task.steps.map((step) => (
                <Box key={step.iteration} sx={{ marginBottom: '12px' }}>
                  <Typography variant="body2" sx={{ fontWeight: 'bold' }}>Iteration {step.iteration}</Typography>
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                    {step.images.map((image) => (
                      <Picture key={image.file} src={imageUrl(uuid, image.file)} href={imageUrl(uuid, image.file, true)} alt={image.file} final={image.final}>
                        {image.final && <Box sx={{ fontWeight: 'bold' }}>✓ Final choice</Box>}
                        <Box>{image.rating === null ? 'not rated' : <>Rating <strong>{image.rating}</strong></>}</Box>
                        <Box sx={{ color: INK_SECONDARY }}>{image.decision_ms === null ? '' : formatDuration(image.decision_ms)}</Box>
                      </Picture>
                    ))}
                  </Box>
                </Box>
              ))}
            </Box>
          ))}
        </>
      )}
    </Box>
  );
};

export default SessionDetail;
