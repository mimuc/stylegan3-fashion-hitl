import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Alert, Box, Button, MenuItem, Tab, Tabs, TextField, Typography } from '@mui/material';
import { answersUrl, csvUrl, getSessions, getSystem, login, logout } from './api';
import { PAGES, RESULTS, USER_STUDY, WEBSITE } from './format';
import Overview from './Overview';
import Sessions from './Sessions';
import SessionDetail from './SessionDetail';
import System, { diskWarning, generatorState } from './System';
import Studies from './Studies';
import Logs from './Logs';
import { INK, ROSE, TINT } from '../../theme';

const SYSTEM_INTERVAL_MS = 30000;
const TABS = { overview: 'Overview', sessions: 'Sessions', studies: 'Studies', system: 'System', logs: 'Logs' };
const PAGE_WIDTH = { boxSizing: 'border-box', maxWidth: '1400px', margin: '0 auto', paddingLeft: '20px', paddingRight: '20px' };
const NO_FILTER = { from: '', to: '', page: '', study: '', result: '' };

const Title = () => <Typography component="h1" sx={{ fontSize: '2rem', fontWeight: 'bold', lineHeight: 1.1, letterSpacing: '-0.025em' }}>Admin</Typography>;

const Login = ({ onLogin }) => {
  const [user, setUser] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const submit = (e) => {
    e.preventDefault();
    login(user, password).then(onLogin).catch((err) => setError(err.message));
  };
  return (
    <Box sx={{ width: '100%', minHeight: '100vh', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '20px', backgroundColor: ROSE }}>
      <Box component="form" onSubmit={submit} sx={{
        display: 'flex', flexDirection: 'column', gap: '16px', width: '100%', maxWidth: '380px', boxSizing: 'border-box', padding: '32px',
        backgroundColor: 'white', color: INK, borderRadius: '14px', textAlign: 'left'
      }}>
        <div><strong>AI-Dress Designer</strong><Title /></div>
        <TextField label="User name" autoComplete="username" value={user} onChange={(e) => setUser(e.target.value)} />
        <TextField label="Password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
        {error && <Alert severity="error">{error}</Alert>}
        <Button type="submit" variant="contained" disabled={!user || !password}>Log in</Button>
      </Box>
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
    <Box sx={{ width: '100%', minWidth: 0, minHeight: '100vh', backgroundColor: TINT, color: INK, textAlign: 'left', userSelect: 'text', WebkitUserSelect: 'text' }}>
      <Box component="header" sx={{ backgroundColor: ROSE }}>
        <Box sx={{ ...PAGE_WIDTH, paddingTop: '20px' }}>
          <strong>AI-Dress Designer</strong>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap', margin: '8px 0' }}>
            <Title />
            <Typography variant="body2" sx={{ flexGrow: 1 }}>{system && <>Generator: <strong>{generatorState(system)}</strong></>}</Typography>
            <Button variant="outlined" onClick={() => { setError(''); setRefresh(refresh + 1); }}>Refresh</Button>
            <Button variant="outlined" onClick={onLogout}>Log out</Button>
          </Box>
          <Tabs value={tab} variant="scrollable" allowScrollButtonsMobile onChange={(e, value) => setParams({ tab: value })}>
            {Object.entries(TABS).map(([key, name]) => <Tab key={key} value={key} label={name} />)}
          </Tabs>
        </Box>
      </Box>

      <Box sx={{ ...PAGE_WIDTH, paddingTop: '24px', paddingBottom: '48px' }}>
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
            <TextField select size="small" label="Study" value={filter.study} onChange={set('study')} sx={{ minWidth: 150 }} slotProps={{ inputLabel: { shrink: true }, select: { displayEmpty: true } }}>
              <MenuItem value="">All</MenuItem>
              <MenuItem value={WEBSITE}>Website visitors</MenuItem>
              <MenuItem value={USER_STUDY}>{USER_STUDY}</MenuItem>
              {data?.studies.map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
            </TextField>
            <TextField select size="small" label="Result" value={filter.result} onChange={set('result')} sx={{ minWidth: 150 }} slotProps={{ inputLabel: { shrink: true }, select: { displayEmpty: true } }}>
              <MenuItem value="">All</MenuItem>
              {RESULTS.map((name) => <MenuItem key={name} value={name}>{name}</MenuItem>)}
            </TextField>
            <Button variant="outlined" onClick={() => setFilter(NO_FILTER)}>Reset</Button>
            <Button variant="outlined" href={csvUrl(filter)}>Download ratings as CSV</Button>
            <Button variant="outlined" href={answersUrl(filter)}>Download answers as CSV</Button>
          </Box>
        )}

        {tab === 'overview' && data && <Overview data={data.overview} />}
        {tab === 'sessions' && !session && data && <Sessions sessions={data.sessions} onOpen={(uuid) => setParams({ tab: 'sessions', session: uuid })} />}
        {session && <SessionDetail key={`${session}${refresh}`} uuid={session} onOpen={(uuid) => setParams({ tab: 'sessions', session: uuid })} onBack={() => setParams({ tab: 'sessions' })} onError={onError} />}
        {tab === 'studies' && <Studies key={refresh} onError={onError} />}
        {tab === 'system' && system && <System system={system} onRefresh={loadSystem} />}
        {tab === 'logs' && <Logs refresh={refresh} onError={onError} />}
      </Box>
    </Box>
  );
};

export default Admin;
