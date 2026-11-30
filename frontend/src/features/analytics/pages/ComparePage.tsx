import {
  Alert,
  Box,
  Card,
  CardContent,
  Chip,
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { banklyticsApi } from '../../../shared/api/banklyticsApi';
import type { ComparisonMode } from '../../../shared/api/backend.types';
import { PageHeader } from '../../../shared/components/PageHeader';
import { SimpleLineChart } from '../../../shared/components/SimpleLineChart';
import { compactNumber, formatValue } from '../../../shared/utils/format';

const modeLabels: Record<ComparisonMode, string> = {
  ABSOLUTE: 'Absolute values',
  GROWTH: 'Year-over-year growth',
  INDEXED: 'Indexed growth (base = 100)',
  NORMALIZED: 'Percent of annual leader',
};

export function ComparePage() {
  const [bankIds, setBankIds] = useState<string[]>([]);
  const [metricCodes, setMetricCodes] = useState(['TOTAL_REVENUE']);
  const [mode, setMode] = useState<ComparisonMode>('ABSOLUTE');
  const [yearFrom, setYearFrom] = useState('');
  const [yearTo, setYearTo] = useState('');
  const banksQuery = useQuery({ queryKey: ['banks', 'compare'], queryFn: () => banklyticsApi.banks.list() });
  const metricsQuery = useQuery({ queryKey: ['metrics'], queryFn: banklyticsApi.catalogs.metrics });
  const yearsQuery = useQuery({ queryKey: ['analytics', 'compare', 'years'], queryFn: () => banklyticsApi.analytics.dashboard() });

  const selectedBankIds = bankIds.length
    ? bankIds
    : (banksQuery.data?.data ?? []).slice(0, 2).map((bank) => bank.id);

  const comparisonQuery = useQuery({
    queryKey: ['analytics', 'compare', selectedBankIds, metricCodes, mode, yearFrom, yearTo],
    queryFn: () => banklyticsApi.analytics.compare({
      bank_ids: selectedBankIds,
      metric_codes: metricCodes,
      mode,
      year_from: yearFrom ? Number(yearFrom) : undefined,
      year_to: yearTo ? Number(yearTo) : undefined,
    }),
    enabled: selectedBankIds.length >= 2 && metricCodes.length > 0,
  });
  const data = comparisonQuery.data;
  const years = yearsQuery.data?.available_years ?? [];
  const error = banksQuery.error ?? metricsQuery.error ?? yearsQuery.error ?? comparisonQuery.error;

  return (
    <>
      <PageHeader
        eyebrow="Comparative intelligence"
        title="Compare banks"
        description="Compare up to five banks using absolute, growth, indexed or normalized views."
      />
      {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}
      <Card sx={{ mb: 2.5 }}><CardContent><Grid container spacing={1.5}>
        <Grid size={{ xs: 12, lg: 4 }}><FormControl fullWidth size="small"><InputLabel>Banks</InputLabel><Select multiple value={selectedBankIds} label="Banks" onChange={(event) => { const values = typeof event.target.value === 'string' ? event.target.value.split(',') : event.target.value; setBankIds(values.slice(0, 5)); }} renderValue={(selected) => `${selected.length} banks selected`}>{(banksQuery.data?.data ?? []).map((bank) => <MenuItem key={bank.id} value={bank.id}>{bank.name_en}</MenuItem>)}</Select></FormControl></Grid>
        <Grid size={{ xs: 12, lg: 3 }}><FormControl fullWidth size="small"><InputLabel>Metrics</InputLabel><Select multiple value={metricCodes} label="Metrics" onChange={(event) => { const values = typeof event.target.value === 'string' ? event.target.value.split(',') : event.target.value; setMetricCodes(values.slice(0, 4)); }} renderValue={(selected) => `${selected.length} metrics selected`}>{(metricsQuery.data ?? []).map((metric) => <MenuItem key={metric.code} value={metric.code}>{metric.name_en}</MenuItem>)}</Select></FormControl></Grid>
        <Grid size={{ xs: 12, sm: 6, lg: 2 }}><FormControl fullWidth size="small"><InputLabel>View</InputLabel><Select value={mode} label="View" onChange={(event) => setMode(event.target.value as ComparisonMode)}>{Object.entries(modeLabels).map(([value, label]) => <MenuItem key={value} value={value}>{label}</MenuItem>)}</Select></FormControl></Grid>
        <Grid size={{ xs: 6, lg: 1.5 }}><FormControl fullWidth size="small"><InputLabel>From</InputLabel><Select value={yearFrom} label="From" onChange={(event) => setYearFrom(event.target.value)}><MenuItem value="">First</MenuItem>{years.map((year) => <MenuItem key={year} value={year}>{year}</MenuItem>)}</Select></FormControl></Grid>
        <Grid size={{ xs: 6, lg: 1.5 }}><FormControl fullWidth size="small"><InputLabel>To</InputLabel><Select value={yearTo} label="To" onChange={(event) => setYearTo(event.target.value)}><MenuItem value="">Latest</MenuItem>{years.map((year) => <MenuItem key={year} value={year}>{year}</MenuItem>)}</Select></FormControl></Grid>
      </Grid></CardContent></Card>

      {selectedBankIds.length < 2 ? <Alert severity="info">Select at least two banks to compare.</Alert> : null}
      <Grid container spacing={2.5}>
        {metricCodes.map((metricCode) => {
          const series = (data?.series ?? []).filter((item) => item.metric_code === metricCode);
          const metricName = series[0]?.metric_name ?? metricCode.replaceAll('_', ' ');
          return <Grid key={metricCode} size={{ xs: 12, xl: metricCodes.length > 1 ? 6 : 12 }}><Card><CardContent><Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'center', mb: 2 }}><Box><Typography variant="h3">{metricName}</Typography><Typography variant="body2" color="text.secondary">{modeLabels[mode]}</Typography></Box><Chip size="small" label={series[0]?.unit_code.replaceAll('_', ' ') ?? 'No data'} /></Stack><SimpleLineChart series={series.map((item) => ({ label: item.bank_name, points: item.points }))} /></CardContent></Card></Grid>;
        })}

        <Grid size={{ xs: 12 }}><Card><CardContent sx={{ p: 0 }}><Box sx={{ p: 2.5 }}><Typography variant="h3">Latest ranking</Typography><Typography variant="body2" color="text.secondary">Raw approved values remain the ranking basis in every view</Typography></Box><Table><TableHead><TableRow><TableCell>Metric</TableCell><TableCell>Rank</TableCell><TableCell>Bank</TableCell><TableCell>Year</TableCell><TableCell align="right">Value</TableCell></TableRow></TableHead><TableBody>{(data?.rankings ?? []).flatMap((ranking) => ranking.entries.map((entry, index) => <TableRow key={`${ranking.metric_code}-${entry.bank_id}`}><TableCell>{ranking.metric_name}</TableCell><TableCell>{index + 1}</TableCell><TableCell sx={{ fontWeight: 700 }}>{entry.bank_name}</TableCell><TableCell>{entry.year} E.C.</TableCell><TableCell align="right">{formatValue(entry.value, ranking.unit_code)}</TableCell></TableRow>))}</TableBody></Table></CardContent></Card></Grid>

        <Grid size={{ xs: 12 }}><Card><CardContent sx={{ p: 0 }}><Box sx={{ p: 2.5 }}><Typography variant="h3">Statistical summary</Typography></Box><Table><TableHead><TableRow><TableCell>Bank</TableCell><TableCell>Metric</TableCell><TableCell align="right">Mean</TableCell><TableCell align="right">Minimum</TableCell><TableCell align="right">Maximum</TableCell><TableCell align="right">Change</TableCell><TableCell align="right">CAGR</TableCell></TableRow></TableHead><TableBody>{(data?.series ?? []).map((series) => <TableRow key={`${series.bank_id}-${series.metric_code}`}><TableCell sx={{ fontWeight: 700 }}>{series.bank_name}</TableCell><TableCell>{series.metric_name}</TableCell><TableCell align="right">{compactNumber(series.summary.mean ?? 0)}</TableCell><TableCell align="right">{compactNumber(series.summary.minimum ?? 0)}</TableCell><TableCell align="right">{compactNumber(series.summary.maximum ?? 0)}</TableCell><TableCell align="right">{series.summary.percentage_change === null ? '—' : `${series.summary.percentage_change.toFixed(1)}%`}</TableCell><TableCell align="right">{series.summary.cagr === null ? '—' : `${series.summary.cagr.toFixed(1)}%`}</TableCell></TableRow>)}</TableBody></Table></CardContent></Card></Grid>
      </Grid>
    </>
  );
}
