import { ArrowDownwardRounded, ArrowUpwardRounded } from '@mui/icons-material';
import { Box, Card, CardContent, Chip, Stack, Typography, alpha } from '@mui/material';
import type { ReactNode } from 'react';

interface MetricCardProps {
  label: string;
  value: string;
  detail: string;
  trend?: 'up' | 'down' | 'neutral';
  icon: ReactNode;
  tone?: 'primary' | 'warning' | 'success';
}

export function MetricCard({
  label,
  value,
  detail,
  trend = 'neutral',
  icon,
  tone = 'primary',
}: MetricCardProps) {
  const trendColor = trend === 'down' ? 'error' : trend === 'up' ? 'success' : 'default';

  return (
    <Card sx={{ height: '100%' }}>
      <CardContent sx={{ p: 2.5, '&:last-child': { pb: 2.5 } }}>
        <Stack sx={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <Box>
            <Typography variant="body2" color="text.secondary" sx={{ fontWeight: 650 }}>
              {label}
            </Typography>
            <Typography variant="h2" sx={{ mt: 0.8 }}>{value}</Typography>
          </Box>
          <Box
            sx={(theme) => ({
              display: 'grid',
              placeItems: 'center',
              width: 42,
              height: 42,
              borderRadius: 2.5,
              color: theme.palette[tone].main,
              bgcolor: alpha(theme.palette[tone].main, 0.1),
            })}
          >
            {icon}
          </Box>
        </Stack>
        <Chip
          size="small"
          color={trendColor}
          variant={trendColor === 'default' ? 'outlined' : 'filled'}
          icon={
            trend === 'up' ? (
              <ArrowUpwardRounded />
            ) : trend === 'down' ? (
              <ArrowDownwardRounded />
            ) : undefined
          }
          label={detail}
          sx={{ mt: 2, fontWeight: 650 }}
        />
      </CardContent>
    </Card>
  );
}
