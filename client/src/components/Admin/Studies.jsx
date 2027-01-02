import React, { useEffect, useState } from 'react';
import { Alert, Box, Button, FormControlLabel, MenuItem, Switch, TextField, Typography } from '@mui/material';
import { getStudies, saveStudy } from './api';
import { Card } from './Charts';

const EMPTY = { name: '', participants: 20, minutes: 60, latent_space: 'z', compensation: '', completion_url: '', open: true };
const FIELDS = Object.keys(EMPTY);
const COUNTED = ['completed', 'in progress', 'questionnaires missing', 'abandoned'];
const linkFor = (name) => `${window.location.origin}/study?study=${name}&PROLIFIC_PID={{%PROLIFIC_PID%}}`;

/** Form for one study, without "study" for a new one */
const Study = ({ study, isWebsite, isDraft, onSaved, onError }) => {
  const isNew = !study;
  const saved = study || { ...EMPTY, open: !isDraft };
  const [values, setValues] = useState(saved);
  const [error, setError] = useState('');
  const [copied, setCopied] = useState(false);
  const changed = FIELDS.some((key) => String(values[key]) !== String(saved[key]));
  const set = (key) => (e) => setValues({ ...values, [key]: key === 'open' ? e.target.checked : e.target.value });
  const started = Object.values(study?.counts || {}).reduce((a, b) => a + b, 0);
  const onlyNew = isNew ? '' : ' A change only applies to new participants.';
  const title = isNew ? 'New study on Prolific' : `${isWebsite ? 'Website visitors' : study.name}${study.open ? '' : ' (closed)'}`;

  const submit = (e) => {
    e.preventDefault();
    setError('');
    const content = Object.fromEntries(FIELDS.map((key) => [key, values[key]]));
    saveStudy({ ...content, participants: Number(values.participants), minutes: Number(values.minutes), is_new: isNew }).then((data) => {
      onSaved(data);
      setValues(isNew ? saved : data.studies.find((s) => s.name === study.name));
    }).catch((err) => (err.status === 401 ? onError(err) : setError(err.message)));
  };
  const copy = () => navigator.clipboard.writeText(linkFor(study.name)).then(() => setCopied(true)).catch(() => setError('The link could not be copied. Please select and copy it.'));

  return (
    <Card title={title}>
      {!isNew && (
        <Typography variant="body2">
          {COUNTED.filter((key) => key === 'completed' || study.counts[key]).map((key) => `${study.counts[key] || 0} ${key}`).join(', ')}, {study.participants} planned
        </Typography>
      )}
      <Box component="form" onSubmit={submit} noValidate sx={{ display: 'grid', gap: '16px', marginTop: '12px' }}>
        {isNew && <TextField size="small" label="Name" value={values.name} onChange={set('name')} helperText="Part of the link. Letters, digits, _ and -. It cannot be changed later." />}
        <TextField size="small" type="number" label="Number of participants" value={values.participants} onChange={set('participants')}
          helperText={`Consent form: "approximately ${values.participants || '...'} people". The study does not close by itself.${onlyNew}`} />
        <TextField size="small" type="number" label="Duration in minutes" value={values.minutes} onChange={set('minutes')}
          helperText={`Consent form: "approximately ${values.minutes || '...'} minutes".${onlyNew}`} />
        <TextField select size="small" label="Latent space" value={values.latent_space} onChange={set('latent_space')} disabled={started > 0}
          helperText={started > 0 ? 'It cannot change anymore, because the study has participants.' : 'It cannot change after the first participant has given consent.'}>
          <MenuItem value="z">z, as in the user study</MenuItem>
          <MenuItem value="w">w</MenuItem>
        </TextField>
        {!isWebsite && (
          <>
            <TextField size="small" label="Compensation" value={values.compensation} onChange={set('compensation')}
              helperText={`Consent form: "You will receive ${values.compensation.trim() || '...'} as compensation."${onlyNew}`} />
            <TextField size="small" label="Completion link from Prolific" value={values.completion_url} onChange={set('completion_url')} placeholder="https://app.prolific.com/submissions/complete?cc=..." slotProps={{ inputLabel: { shrink: true } }} />
          </>
        )}
        <FormControlLabel disabled={isDraft && !isWebsite} control={<Switch checked={values.open} onChange={set('open')} />}
          label={isDraft && !isWebsite ? 'Closed, because the consent form is still a draft' : 'Open for new participants'} />
        {!isNew && !isWebsite && (
          <Box>
            <Typography variant="body2">Study link for Prolific</Typography>
            <Typography variant="body2" sx={{ overflowWrap: 'anywhere', fontFamily: 'monospace' }}>{linkFor(study.name)}</Typography>
          </Box>
        )}
        {error && <Alert severity="error">{error}</Alert>}
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: '12px' }}>
          <Button type="submit" variant="contained" disabled={!changed}>{isNew ? 'Add study' : changed ? 'Save' : 'Saved'}</Button>
          {!isNew && !isWebsite && <Button variant="outlined" onClick={copy}>{copied ? 'Copied' : 'Copy link'}</Button>}
        </Box>
      </Box>
    </Card>
  );
};

const Studies = ({ onError }) => {
  const [data, setData] = useState(null);
  useEffect(() => { getStudies().then(setData).catch(onError); }, []);
  if (!data) return null;
  const shared = { isDraft: data.is_draft, onSaved: setData, onError };
  return (
    <Box sx={{ display: 'grid', gap: '16px', maxWidth: '760px' }}>
      <Typography variant="body2">
        The link of a study on Prolific asks for the Prolific ID, shows the consent form with the compensation and leads back to Prolific at the end.
        Visitors of /study without such a link get no compensation. A closed study accepts no new participants, those who have started can finish.
        Sessions marked as &quot;test&quot; or &quot;exclude&quot; are not counted.
      </Typography>
      {data.is_draft && (
        <Alert severity="warning">
          The consent form is still a draft, so studies on Prolific stay closed. When the text is approved, remove &quot;draft&quot; from questionnaires.json and restart the server.
        </Alert>
      )}
      {data.studies.map((study) => <Study key={study.name} study={study} isWebsite={study.name === data.website} {...shared} />)}
      <Study {...shared} />
    </Box>
  );
};

export default Studies;
