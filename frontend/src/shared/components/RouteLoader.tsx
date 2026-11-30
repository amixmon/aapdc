import { Box, CircularProgress } from '@mui/material';

export function RouteLoader() {
  return (
    <Box
      role="status"
      aria-label="Loading page"
      sx={{ minHeight: 240, display: 'grid', placeItems: 'center' }}
    >
      <CircularProgress size={34} />
    </Box>
  );
}

