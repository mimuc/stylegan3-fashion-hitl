import { API_ENTRY_POINT } from '../ImageRating/api';

const ADMIN = `${API_ENTRY_POINT}admin/`;

// The login is a cookie that the browser sends along. Errors have the HTTP status, 401 means not logged in.
const request = async (path, body) => {
  const response = await fetch(ADMIN + path, body === undefined ? {} : {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({ message: `Server error ${response.status}` }));
  if (data.status !== 'success') throw Object.assign(new Error(data.message), { status: response.status });
  return data;
};

const query = (filter) => new URLSearchParams(Object.entries(filter).filter(([, value]) => value));

export const login = (user, password) => request('login', { user, password });
export const logout = () => request('logout', {});
export const getSystem = () => request('system');
export const getLogs = (date) => request(`logs?${query({ date })}`);
export const getSessions = (filter) => request(`sessions?${query(filter)}`);
export const getSession = (uuid) => request(`sessions/${uuid}`);
export const setMark = (uuid, mark, note) => request(`sessions/${uuid}/mark`, { mark, note });
export const getStudies = () => request('studies');
export const saveStudy = (study) => request('studies', study);

export const csvUrl = (filter) => `${ADMIN}ratings.csv?${query(filter)}`;
export const answersUrl = (filter) => `${ADMIN}answers.csv?${query(filter)}`;
export const zipUrl = (uuid) => `${ADMIN}sessions/${uuid}.zip`;
export const imageUrl = (uuid, file, full = false) => `${ADMIN}sessions/${uuid}/images/${file}${full ? '?full=1' : ''}`;
export const targetUrl = (name) => `${ADMIN}targets/${name}`;
