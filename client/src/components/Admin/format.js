export const PAGES = { study: 'Study', rate: 'Rate', free: 'Free', unknown: 'Older' };
export const WEBSITE = '(website)';  // name on the server for sessions of /study without a study on Prolific
export const USER_STUDY = 'User study 2025';  // its answers were imported from Qualtrics
export const RESULTS = ['satisfied', 'skipped', 'completed', 'questionnaires missing', 'in progress', 'abandoned', 'not started'];

// "2026-12-28T14:05:09+01:00" -> "2026-12-28 14:05", in the time of the server
export const formatTime = (iso) => iso.slice(0, 16).replace('T', ' ');

export const formatDuration = (ms) => {
  if (ms === null || ms === undefined) return '–';
  if (ms < 60000) return `${(ms / 1000).toFixed(1)} s`;
  const seconds = Math.round(ms / 1000);
  return `${Math.floor(seconds / 60)} min ${seconds % 60} s`;
};

export const formatNumber = (value, digits = 0) => (value === null || value === undefined ? '–' : value.toFixed(digits));
