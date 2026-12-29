import { createTheme } from '@mui/material/styles';

// Same colors as the project website, see Landing.css
export const ROSE = '#f4b8c4';
export const TINT = '#fdf1f3';
export const RED = '#a50f2d';
export const INK = '#1d1417';
export const INK_SECONDARY = '#6d5f63';
export const BORDER = '#ecd9dd';

// Chart colors, checked for color blindness and contrast on white
export const TASK_COLORS = { A: RED, B: '#3b78d8' };
export const RESULT_COLORS = { satisfied: '#00856f', skipped: '#d08a00', abandoned: '#d9588f' };

export const theme = createTheme({
  palette: {
    primary: { main: RED },
    text: { primary: INK, secondary: INK_SECONDARY },
    divider: BORDER,
  },
  typography: { fontFamily: 'Arial, sans-serif' },
  components: {
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: {
          textTransform: 'none', fontWeight: 'bold',
          '&.MuiButton-outlined, &.MuiButton-contained': { minHeight: 40, padding: '0 20px', borderRadius: 20, border: `2px solid ${INK}` },
          '&.MuiButton-outlined': { color: INK },
          '&.MuiButton-contained': { backgroundColor: INK, color: 'white' },
          '&.MuiButton-outlined:hover, &.MuiButton-contained:hover': { backgroundColor: RED, borderColor: RED, color: 'white' },
          '&.MuiButton-outlined.Mui-disabled, &.MuiButton-contained.Mui-disabled': { backgroundColor: '#e4e4e4', borderColor: '#e4e4e4', color: INK_SECONDARY },
          '&.Mui-focusVisible': { outline: `3px solid ${RED}`, outlineOffset: 3 },
        },
      },
    },
    MuiDialog: { styleOverrides: { paper: { borderRadius: 14 } } },
    MuiDialogActions: { styleOverrides: { root: { padding: '0 24px 20px' } } },
    MuiTabs: { styleOverrides: { indicator: { height: 4, backgroundColor: INK } } },
    MuiTab: {
      styleOverrides: {
        root: {
          textTransform: 'none', fontSize: '1rem', color: INK, minWidth: 0, padding: '12px',
          '&.Mui-selected': { color: INK, fontWeight: 'bold' },
          '&.Mui-focusVisible': { outline: `3px solid ${RED}`, outlineOffset: -3 },
        },
      },
    },
    MuiOutlinedInput: { styleOverrides: { root: { backgroundColor: 'white' } } },
    MuiTableCell: { styleOverrides: { root: { borderColor: BORDER }, head: { fontWeight: 'bold' } } },
  },
});
