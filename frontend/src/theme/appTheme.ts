import { alpha, createTheme } from '@mui/material/styles';

export const appTheme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: '#229ED9',
      light: '#64B5EF',
      dark: '#147EB3',
      contrastText: '#ffffff',
    },
    secondary: {
      main: '#d89b35',
      light: '#f0bc62',
      dark: '#a76d12',
      contrastText: '#1c1b17',
    },
    background: {
      default: '#f4f8fb',
      paper: '#ffffff',
    },
    text: {
      primary: '#17212b',
      secondary: '#60717d',
    },
    divider: alpha('#229ED9', 0.12),
    success: { main: '#2e7d57' },
    warning: { main: '#b7791f' },
    error: { main: '#b54747' },
  },
  shape: {
    borderRadius: 12,
  },
  typography: {
    fontFamily:
      'Roboto, "Noto Sans Ethiopic", "Segoe UI", system-ui, -apple-system, sans-serif',
    h1: { fontSize: '2rem', fontWeight: 750, letterSpacing: '-0.025em' },
    h2: { fontSize: '1.5rem', fontWeight: 720, letterSpacing: '-0.018em' },
    h3: { fontSize: '1.125rem', fontWeight: 700 },
    button: { fontWeight: 650, textTransform: 'none' },
    overline: { fontWeight: 700, letterSpacing: '0.08em' },
  },
  components: {
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: { root: { borderRadius: 6, minHeight: 40 } },
    },
    MuiCard: {
      defaultProps: { elevation: 0 },
      styleOverrides: {
        root: ({ theme }) => ({
          border: `1px solid ${theme.palette.divider}`,
        }),
      },
    },
    MuiPaper: {
      defaultProps: { elevation: 0 },
      styleOverrides: { root: { boxShadow: 'none' } },
    },
    MuiTextField: {
      defaultProps: { size: 'small' },
    },
    MuiTableCell: {
      styleOverrides: {
        head: ({ theme }) => ({
          backgroundColor: alpha(theme.palette.primary.main, 0.035),
          color: theme.palette.text.secondary,
          fontSize: '0.75rem',
          fontWeight: 750,
          letterSpacing: '0.045em',
          textTransform: 'uppercase',
        }),
      },
    },
  },
});
