import { Button, Card, CardContent, Typography } from '@mui/material';
import { useNavigate } from 'react-router-dom';

export function NotFoundPage() {
  const navigate = useNavigate();
  return (
    <Card>
      <CardContent sx={{ py: 9, textAlign: 'center' }}>
        <Typography variant="overline" color="primary.main">404</Typography>
        <Typography variant="h1">Page not found</Typography>
        <Typography color="text.secondary" sx={{ mt: 1, mb: 3 }}>The page may have moved or does not exist.</Typography>
        <Button variant="contained" onClick={() => navigate('/dashboard')}>Go to dashboard</Button>
      </CardContent>
    </Card>
  );
}
