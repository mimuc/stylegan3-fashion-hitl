import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Alert, Box, Button, MenuItem, Tab, Tabs, TextField, Typography } from '@mui/material';
import { csvUrl, getSessions, getSystem, login, logout } from './api';
import { PAGES, RESULTS } from './format';
import Overview from './Overview';
import Sessions from './Sessions';
import SessionDetail from './SessionDetail';
import System, { diskWarning, generatorState } from './System';
import Logs from './Logs';

const SYSTEM_INTERVAL_MS = 30000;
const TABS = { overview: 'Overview', sessions: 'Sessions', system: 'System', logs: 'Logs' };
const NO_FILTER = { from: '', to: '', page: '', result: '' };

const Login = ({ onLogin }) => {
  const [user, setUser] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const submit = (e) => {
    e.preventDefault();
    login(user, password).then(onLogin).catch((err) => setError(err.message));
  };
  return (
    <Box component="form" onSubmit={submit} sx={{
      display: 'flex', flexDirection: 'column', gap: '16px', width: '100%', maxWidth: '320px', margin: '0 auto', padding: '7rem 15px 2rem'
    }}>
      <Typography variant="h5" component="h1" sx={{ fontFamily: 'Arial, sans-serif', fontWeight: 'bold' }}>Admin</Typography>
      <TextField label="User name" autoComplete="username" value={user} onChange={(e) => setUser(e.target.value)} />
      <TextField label="Password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
      {error && <Alert severity="error">{error}</Alert>}
      <Button type="submit" variant="contained" color="white" disabled={!user || !password}>Log in</Button>
    </Box>
  );
};

const Admin = () => {
  const [loggedIn, setLoggedIn] = useState(null);  // null: not known yet
  const [system, setSystem] = useState(null);
  const [data, setData] = useState(null);
  const [filter, setFilter] = useState(NO_FILTER);
  const [refresh, setRefresh] = useState(0);
  const [error, setError] = useState('');

  // Tab and session are part of the address, so that reload and the back button work
  const [params, setParams] = useSearchParams();
  const tab = TABS[params.get('tab')] ? params.get('tab') : 'overview';
  const session = tab === 'sessions' ? params.get('session') : null;

  const onError = (e) => {
    if (e.status === 401) setLoggedIn(false);
    else setError(e.message);
  };
  const loadSystem = () => getSystem().then((result) => { setSystem(result); setLoggedIn(true); }).catch((e) => {
    if (loggedIn === null) setLoggedIn(false);  // e.g. the admin area is disabled, the login form shows the reason
    else onError(e);
  });

  useEffect(() => {
    if (loggedIn === false) return undefined;
    loadSystem();
    const id = setInterval(loadSystem, SYSTEM_INTERVAL_MS);
    return () => clearInterval(id);
  }, [loggedIn, refresh]);

  const needsData = ['overview', 'sessions'].includes(tab) && !session;
  useEffect(() => {
    if (!loggedIn || !needsData) return undefined;
    let active = true;  // a late answer must not replace the one of a newer filter
    getSessions(filter).then((result) => { if (active) { setData(result); setError(''); } }).catch((e) => active && onError(e));
    return () => { active = false; };
  }, [loggedIn, needsData, filter, refresh]);

  if (loggedIn === null) return null;
  if (!loggedIn) return <Login onLogin={() => { setError(''); setLoggedIn(true); }} />;

  const set = (key) => (e) => setFilter({ ...filter, [key]: e.target.value });
  const onLogout = () => logout().then(() => { setData(null); setSystem(null); setLoggedIn(false); }).catch(onError);

  return (
    <Box sx={{ width: '100%', minWidth: 0, boxSizing: 'border-box', maxWidth: '1400px', margin: '0 auto', padding: '4rem 15px 2rem', textAlign: 'left', userSelect: 'text', WebkitUserSelect: 'text' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}>
        <Typography variant="h5" component="h1" sx={{ fontFamily: 'Arial, sans-serif', fontWeight: 'bold' }}>Admin</Typography>
        <Typography variant="body2" sx={{ flexGrow: 1 }}>{system && <>Generator: <strong>{generatorState(system)}</strong></>}</Typography>
        <Button variant="contained" color="white" onClick={() => { setError(''); setRefresh(refresh + 1); }}>Refresh</Button>
        <Button variant="contained" color="white" onClick={onLogout}>Log out</Button>
      </Box>
      <Tabs value={tab} onChange={(e, value) => setParams({ tab: value })} sx={{ marginBottom: '1rem' }}>
        {Object.entries(TABS).map(([key, name]) => <Tab key={key} value={key} label={name} sx={{ textTransform: 'none' }} />)}
      </Tabs>

      {system && diskWarning(system) && <Alert severity="warning" sx={{ marginBottom: '1rem' }}>{diskWarning(system)}</Alert>}
      {error && <Alert severity="error" sx={{ marginBottom: '1rem' }}>{error}</Alert>}

      {needsData && (
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: '12px', marginBottom: '1rem' }}>
          <TextField type="date" size="small" label="From" value={filter.from} onChange={set('from')} slotProps={{ inputLabel: { shrink: true } }} />
          <TextField type="date" size="small" label="To" value={filter.to} onChange={set('to')} slotProps={{ inputLabel: { shrink: true } }} />
          <TextField select size="small" label="Page" value={filter.page} onChange={set('page')} sx={{ minWidth: 150 }} slotProps={{ inputLabel: { shrink: true }, select: { displayEmpty: true } }}>
            <MenuItem value="">All</MenuItem>
            {Object.entries(PAGES).map(([key, name]) => <MenuItem key={key} value={key}>{name}</MenuItem>)}
          </TextField>
          <TextField select size="small" label="Result" value={filter.result} onChange={set('result')} sx={{ minWidth: 150 }} slotProps={{ inputLabel: { shrink: true }, select: { displayEmpty: true } }}>
            <MenuItem value="">All</MenuItem>
            {RESULTS.map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
          </TextField>
          <Button variant="contained" color="white" onClick={() => setFilter(NO_FILTER)}>Reset</Button>
          <Button variant="contained" color="white" href={csvUrl(filter)}>Download ratings as CSV</Button>
        </Box>
      )}

      {tab === 'overview' && data && <Overview data={data.overview} />}
      {tab === 'sessions' && !session && data && <Sessions sessions={data.sessions} onOpen={(uuid) => setParams({ tab: 'sessions', session: uuid })} />}
      {session && <SessionDetail key={`${session}${refresh}`} uuid={session} onBack={() => setParams({ tab: 'sessions' })} onError={onError} />}
      {tab === 'system' && system && <System system={system} onRefresh={loadSystem} />}
      {tab === 'logs' && <Logs refresh={refresh} onError={onError} />}
    </Box>
  );
};

export default Admin;
