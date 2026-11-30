import { LockRounded } from '@mui/icons-material';
import { Box, Button, Card, CardContent, Typography } from '@mui/material';
import { useNavigate } from 'react-router-dom';

export function UnauthorizedPage() {
  const navigate = useNavigate();

  return (
    <Card>
      <CardContent sx={{ py: 9, textAlign: 'center' }}>
        <Box sx={{ color: 'warning.main', mb: 1.5 }}><LockRounded fontSize="large" /></Box>
        <Typography variant="h1">Access restricted</Typography>
        <Typography color="text.secondary" sx={{ mt: 1, mb: 3 }}>
          Your current role does not have access to this area.
        </Typography>
        <Button variant="contained" onClick={() => navigate('/dashboard')}>Return to dashboard</Button>
      </CardContent>
    </Card>
  );
}
