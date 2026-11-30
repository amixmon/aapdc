import { ArrowBackRounded } from '@mui/icons-material';
import {
  Alert,
  Avatar,
  Box,
  Button,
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
import { Link, useParams } from 'react-router-dom';

import { banklyticsApi } from '../../../shared/api/banklyticsApi';
import { PageHeader } from '../../../shared/components/PageHeader';
import { SimpleLineChart } from '../../../shared/components/SimpleLineChart';
import { compactNumber, formatNumber, formatValue } from '../../../shared/utils/format';

const defaultMetrics = [
  'TOTAL_REVENUE',
  'TOTAL_EXPENSE',
  'PROFIT_BEFORE_TAX',
  'CUSTOMER_DEPOSITS',
  'TOTAL_CAPITAL',
  'NPL',
  'LOANS',
  'CUSTOMER_COUNT',
];

export function BankDetailPage() {
  const { bankId = '' } = useParams();
  const [metricCodes, setMetricCodes] = useState<string[]>(defaultMetrics);
  const [yearFrom, setYearFrom] = useState('');
  const [yearTo, setYearTo] = useState('');
  const metricsQuery = useQuery({ queryKey: ['metrics'], queryFn: banklyticsApi.catalogs.metrics });
  const overviewQuery = useQuery({
    queryKey: ['analytics', 'bank', bankId, 'overview'],
    queryFn: () => banklyticsApi.analytics.bank(bankId),
    enabled: Boolean(bankId),
  });
  const detailQuery = useQuery({
    queryKey: ['analytics', 'bank', bankId, metricCodes, yearFrom, yearTo],
    queryFn: () => banklyticsApi.analytics.bank(bankId, {
      metric_codes: metricCodes,
      year_from: yearFrom ? Number(yearFrom) : undefined,
      year_to: yearTo ? Number(yearTo) : undefined,
    }),
    enabled: Boolean(bankId) && metricCodes.length > 0,
  });
  const data = detailQuery.data;
  const years = overviewQuery.data?.available_years ?? [];
  const error = metricsQuery.error ?? overviewQuery.error ?? detailQuery.error;
  const monetarySeries = (data?.metric_series ?? []).filter((item) => item.unit_code === 'ETB');
  const otherSeries = (data?.metric_series ?? []).filter((item) => item.unit_code !== 'ETB');
  const latestValues = (data?.metric_series ?? []).map((series) => ({
    ...series,
    latest: series.points.at(-1),
  })).filter((series) => series.latest);
  const strongestCorrelations = [...(data?.correlations ?? [])]
    .sort((first, second) => Math.abs(second.coefficient) - Math.abs(first.coefficient))
    .slice(0, 5);

  return (
    <>
      <PageHeader
        eyebrow={data?.bank.code ?? 'Bank analytics'}
        title={data?.bank.name_en ?? 'Bank detail'}
        description="Verified history, descriptive statistics, ratios, coverage, branches and infrastructure."
        actions={<Button component={Link} to="/banks" startIcon={<ArrowBackRounded />}>Bank directory</Button>}
      />
      {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}

      {data ? (
        <>
          <Card sx={{ mb: 2.5 }}><CardContent><Stack direction={{ xs: 'column', md: 'row' }} spacing={2.5} sx={{ alignItems: { md: 'center' } }}><Avatar src={data.bank.logo_url ?? undefined} variant="rounded" sx={{ width: 82, height: 82, bgcolor: 'primary.main' }}>{data.bank.code.slice(0, 2)}</Avatar><Box sx={{ flex: 1 }}><Typography variant="h2">{data.bank.name_en}</Typography><Typography color="text.secondary">{data.bank.profile?.headquarters_address ?? 'Headquarters not recorded'} · {data.bank.ownership_type.replaceAll('_', ' ')}</Typography><Stack direction="row" spacing={1} sx={{ mt: 1 }}><Chip size="small" label={data.bank.bank_type.replaceAll('_', ' ')} /><Chip size="small" color={data.bank.is_active ? 'success' : 'default'} label={data.bank.is_active ? 'Active' : 'Inactive'} /></Stack></Box><Box><Typography variant="overline">Core completeness</Typography><Typography variant="h2">{data.completeness.percentage.toFixed(1)}%</Typography></Box></Stack></CardContent></Card>

          <Stack direction={{ xs: 'column', lg: 'row' }} spacing={1.5} sx={{ mb: 2.5 }}>
            <FormControl size="small" sx={{ minWidth: 360, flex: 1 }}><InputLabel>Metrics</InputLabel><Select multiple value={metricCodes} label="Metrics" onChange={(event) => setMetricCodes(typeof event.target.value === 'string' ? event.target.value.split(',') : event.target.value)} renderValue={(selected) => `${selected.length} metrics selected`}>{(metricsQuery.data ?? []).map((metric) => <MenuItem key={metric.code} value={metric.code}>{metric.name_en}</MenuItem>)}</Select></FormControl>
            <FormControl size="small" sx={{ minWidth: 150 }}><InputLabel>From year</InputLabel><Select value={yearFrom} label="From year" onChange={(event) => setYearFrom(event.target.value)}><MenuItem value="">First available</MenuItem>{years.map((year) => <MenuItem key={year} value={year}>{year} E.C.</MenuItem>)}</Select></FormControl>
            <FormControl size="small" sx={{ minWidth: 150 }}><InputLabel>To year</InputLabel><Select value={yearTo} label="To year" onChange={(event) => setYearTo(event.target.value)}><MenuItem value="">Latest available</MenuItem>{years.map((year) => <MenuItem key={year} value={year}>{year} E.C.</MenuItem>)}</Select></FormControl>
          </Stack>

          <Grid container spacing={2} sx={{ mb: 2.5 }}>{latestValues.slice(0, 6).map((series) => <Grid key={series.metric_code} size={{ xs: 12, sm: 6, lg: 4, xl: 2 }}><Card><CardContent><Typography variant="overline">{series.metric_name}</Typography><Typography variant="h3">{formatValue(series.latest!.value, series.unit_code)}</Typography><Typography variant="caption" color="text.secondary">{series.latest!.year} E.C.</Typography></CardContent></Card></Grid>)}</Grid>

          <Grid container spacing={2.5}>
            <Grid size={{ xs: 12, xl: 8 }}><Card><CardContent><Typography variant="h3">Financial trends</Typography><Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>Hover a point to inspect its value</Typography><SimpleLineChart series={monetarySeries.map((series) => ({ label: series.metric_name, points: series.points }))} valueLabel="ETB" /></CardContent></Card></Grid>
            <Grid size={{ xs: 12, xl: 4 }}><Card><CardContent><Typography variant="h3" sx={{ mb: 2 }}>Automatic observations</Typography><Stack spacing={1.5}>{data.observations.map((observation) => <Typography key={observation} variant="body2" sx={{ pl: 1.5, borderLeft: 3, borderColor: 'primary.main' }}>{observation}</Typography>)}</Stack></CardContent></Card></Grid>
            {otherSeries.length ? <Grid size={{ xs: 12, xl: 6 }}><Card><CardContent><Typography variant="h3" sx={{ mb: 2 }}>Operational trends</Typography><SimpleLineChart series={otherSeries.map((series) => ({ label: series.metric_name, points: series.points }))} /></CardContent></Card></Grid> : null}
            <Grid size={{ xs: 12, xl: 6 }}><Card><CardContent><Typography variant="h3">Calculated ratios and growth</Typography><Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>Calculated only where both source metrics exist</Typography><SimpleLineChart series={data.ratio_series.map((series) => ({ label: series.metric_name, points: series.points }))} valueLabel="percent" /></CardContent></Card></Grid>

            <Grid size={{ xs: 12 }}><Card><CardContent sx={{ p: 0 }}><Box sx={{ p: 2.5 }}><Typography variant="h3">Descriptive statistics</Typography><Typography variant="body2" color="text.secondary">Population statistics across the selected period</Typography></Box><Table><TableHead><TableRow><TableCell>Metric</TableCell><TableCell align="right">Mean</TableCell><TableCell align="right">Median</TableCell><TableCell align="right">Minimum</TableCell><TableCell align="right">Maximum</TableCell><TableCell align="right">Std. deviation</TableCell><TableCell align="right">CAGR</TableCell></TableRow></TableHead><TableBody>{data.metric_series.map((series) => <TableRow key={series.metric_code}><TableCell>{series.metric_name}</TableCell><TableCell align="right">{compactNumber(series.summary.mean ?? 0)}</TableCell><TableCell align="right">{compactNumber(series.summary.median ?? 0)}</TableCell><TableCell align="right">{compactNumber(series.summary.minimum ?? 0)}</TableCell><TableCell align="right">{compactNumber(series.summary.maximum ?? 0)}</TableCell><TableCell align="right">{compactNumber(series.summary.standard_deviation ?? 0)}</TableCell><TableCell align="right">{series.summary.cagr === null ? '—' : `${series.summary.cagr.toFixed(1)}%`}</TableCell></TableRow>)}</TableBody></Table></CardContent></Card></Grid>

            <Grid size={{ xs: 12, lg: 7 }}><Card><CardContent sx={{ p: 0 }}><Box sx={{ p: 2.5 }}><Typography variant="h3">Data completeness</Typography><Typography variant="body2" color="text.secondary">Six core metrics expected per reporting year</Typography></Box><Table><TableHead><TableRow><TableCell>Year</TableCell><TableCell>Available</TableCell><TableCell>Coverage</TableCell><TableCell>Missing metrics</TableCell></TableRow></TableHead><TableBody>{data.completeness.cells.map((cell) => <TableRow key={cell.year}><TableCell>{cell.year} E.C.</TableCell><TableCell>{cell.observed}/{cell.expected}</TableCell><TableCell><Chip size="small" color={cell.percentage >= 80 ? 'success' : 'warning'} label={`${cell.percentage.toFixed(0)}%`} /></TableCell><TableCell>{cell.missing_metric_codes.length ? cell.missing_metric_codes.join(', ').replaceAll('_', ' ') : 'Complete'}</TableCell></TableRow>)}</TableBody></Table></CardContent></Card></Grid>
            <Grid size={{ xs: 12, lg: 5 }}><Card><CardContent><Typography variant="h3" sx={{ mb: 2 }}>Data quality</Typography><Grid container spacing={2}><Grid size={6}><Typography variant="overline">Verified values</Typography><Typography variant="h2">{data.quality.total}</Typography></Grid><Grid size={6}><Typography variant="overline">Low confidence</Typography><Typography variant="h2">{data.quality.low_confidence}</Typography></Grid><Grid size={6}><Typography variant="overline">Missing</Typography><Typography variant="h2">{data.quality.missing}</Typography></Grid><Grid size={6}><Typography variant="overline">Without source</Typography><Typography variant="h2">{data.quality.without_source}</Typography></Grid></Grid>{strongestCorrelations.length ? <><Typography variant="h3" sx={{ mt: 3, mb: 1.5 }}>Strongest correlations</Typography>{strongestCorrelations.map((item) => <Typography key={`${item.first_metric_code}-${item.second_metric_code}`} variant="body2" sx={{ mb: 0.75 }}>{item.first_metric_code.replaceAll('_', ' ')} ↔ {item.second_metric_code.replaceAll('_', ' ')}: <strong>{item.coefficient.toFixed(2)}</strong></Typography>)}</> : null}</CardContent></Card></Grid>

            <Grid size={{ xs: 12, lg: 6 }}><Card><CardContent sx={{ p: 0 }}><Box sx={{ p: 2.5 }}><Typography variant="h3">Branch history</Typography></Box><Table><TableHead><TableRow><TableCell>Year</TableCell><TableCell align="right">Addis Ababa</TableCell><TableCell align="right">Regional</TableCell><TableCell align="right">Nationwide</TableCell></TableRow></TableHead><TableBody>{data.branches.map((branch) => <TableRow key={branch.id}><TableCell>{branch.reporting_period.label}</TableCell><TableCell align="right">{formatNumber(branch.addis_ababa_branches)}</TableCell><TableCell align="right">{formatNumber(branch.regional_branches)}</TableCell><TableCell align="right">{formatNumber(branch.nationwide_total_branches)}</TableCell></TableRow>)}</TableBody></Table></CardContent></Card></Grid>
            <Grid size={{ xs: 12, lg: 6 }}><Card><CardContent><Typography variant="h3" sx={{ mb: 2 }}>Infrastructure</Typography><Stack spacing={1.5}>{data.infrastructure.map((item) => <Box key={item.id} sx={{ pb: 1.5, borderBottom: 1, borderColor: 'divider' }}><Stack direction="row" sx={{ justifyContent: 'space-between' }}><Typography sx={{ fontWeight: 700 }}>{item.building_name ?? 'Headquarters building'}</Typography><Chip size="small" label={item.headquarters_ownership.replaceAll('_', ' ')} /></Stack><Typography variant="body2" color="text.secondary">{item.address ?? 'Address not recorded'}{item.number_of_floors ? ` · ${item.number_of_floors} floors` : ''}</Typography></Box>)}{data.infrastructure.length === 0 ? <Typography color="text.secondary">No infrastructure information available.</Typography> : null}</Stack></CardContent></Card></Grid>
          </Grid>
        </>
      ) : null}
    </>
  );
}
