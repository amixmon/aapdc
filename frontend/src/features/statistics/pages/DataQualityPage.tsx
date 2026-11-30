import { Alert, Card, CardContent, Chip, Grid, Stack, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';

import { banklyticsApi } from '../../../shared/api/banklyticsApi';
import { PageHeader } from '../../../shared/components/PageHeader';

export function DataQualityPage() {
  const statisticsQuery = useQuery({ queryKey: ['statistics', 'quality'], queryFn: () => banklyticsApi.statistics.list() });
  const records = statisticsQuery.data?.data ?? [];
  const issues = records.filter((record) => record.is_missing || record.status === 'REJECTED' || record.quality_confidence === 'LOW' || !record.source);
  const summaries = [
    ['Explicitly missing', records.filter((record) => record.is_missing).length],
    ['Rejected', records.filter((record) => record.status === 'REJECTED').length],
    ['Low confidence', records.filter((record) => record.quality_confidence === 'LOW').length],
    ['Without source', records.filter((record) => !record.source).length],
  ] as const;
  return <>
    <PageHeader eyebrow="Quality control" title="Data quality" description="Live quality signals from source tracking, confidence, missing values and review outcomes." />
    {statisticsQuery.error ? <Alert severity="error" sx={{ mb: 2 }}>{statisticsQuery.error.message}</Alert> : null}
    <Grid container spacing={2} sx={{ mb: 2.5 }}>{summaries.map(([label, value]) => <Grid key={label} size={{ xs: 6, lg: 3 }}><Card><CardContent><Typography variant="overline">{label}</Typography><Typography variant="h2">{value}</Typography></CardContent></Card></Grid>)}</Grid>
    <Card><CardContent sx={{ p: 0 }}><Stack sx={{ p: 2.5 }}><Typography variant="h3">Records requiring attention</Typography><Typography variant="body2" color="text.secondary">Unusual values are surfaced for review without being silently changed.</Typography></Stack><Table><TableHead><TableRow><TableCell>Period</TableCell><TableCell>Metric</TableCell><TableCell>Status</TableCell><TableCell>Signal</TableCell><TableCell>Notes</TableCell></TableRow></TableHead><TableBody>{issues.map((record) => { const signal = record.is_missing ? 'Missing' : record.status === 'REJECTED' ? 'Rejected' : record.quality_confidence === 'LOW' ? 'Low confidence' : 'No source'; return <TableRow key={record.id}><TableCell>{record.reporting_period.label}</TableCell><TableCell>{record.metric.name_en}</TableCell><TableCell><Chip size="small" label={record.status.replaceAll('_',' ')} /></TableCell><TableCell>{signal}</TableCell><TableCell>{record.rejection_reason ?? record.notes ?? '—'}</TableCell></TableRow>; })}</TableBody></Table></CardContent></Card>
  </>;
}
