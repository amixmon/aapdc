import { Alert, Card, CardContent, FormControl, InputLabel, MenuItem, Select, Stack, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { banklyticsApi } from '../../../shared/api/banklyticsApi';
import { PageHeader } from '../../../shared/components/PageHeader';
import { SimpleLineChart } from '../../../shared/components/SimpleLineChart';

export function ForecastsPage() {
  const [bankId, setBankId] = useState('');
  const [metricCode, setMetricCode] = useState('');
  const [yearFrom, setYearFrom] = useState('');
  const [yearTo, setYearTo] = useState('');
  const [horizon, setHorizon] = useState(3);
  const [method, setMethod] = useState<'LINEAR' | 'CAGR'>('LINEAR');
  const banks = useQuery({ queryKey: ['banks', 'forecast'], queryFn: () => banklyticsApi.banks.list() });
  const metrics = useQuery({ queryKey: ['metrics', 'forecast'], queryFn: banklyticsApi.catalogs.metrics });
  const result = useQuery({
    queryKey: ['forecast', bankId, metricCode, yearFrom, yearTo, horizon, method],
    queryFn: () => banklyticsApi.forecasts.get({ bank_id: bankId, metric_code: metricCode, year_from: yearFrom ? Number(yearFrom) : undefined, year_to: yearTo ? Number(yearTo) : undefined, horizon, method }),
    enabled: Boolean(bankId && metricCode), retry: false,
  });
  const historical = result.data?.points.filter((point) => !point.forecast) ?? [];
  const projected = result.data?.points.filter((point) => point.forecast) ?? [];
  const years = [...new Set(historical.map((point) => point.year))];
  return <>
    <PageHeader eyebrow="Planning" title="Forecasts" description="Simple projections from current approved historical values." />
    {result.error ? <Alert severity="error" sx={{ mb: 2 }}>{result.error.message}</Alert> : null}
    <Card sx={{ mb: 2 }}><CardContent><Stack direction={{ xs: 'column', md: 'row' }} spacing={1.25}>
      <FormControl size="small" sx={{ minWidth: 220 }}><InputLabel>Bank</InputLabel><Select value={bankId} label="Bank" onChange={(event) => setBankId(event.target.value)}>{(banks.data?.data ?? []).map((bank) => <MenuItem key={bank.id} value={bank.id}>{bank.name_en}</MenuItem>)}</Select></FormControl>
      <FormControl size="small" sx={{ minWidth: 210 }}><InputLabel>Metric</InputLabel><Select value={metricCode} label="Metric" onChange={(event) => setMetricCode(event.target.value)}>{(metrics.data ?? []).map((metric) => <MenuItem key={metric.code} value={metric.code}>{metric.name_en}</MenuItem>)}</Select></FormControl>
      <FormControl size="small" sx={{ minWidth: 120 }}><InputLabel>From</InputLabel><Select value={yearFrom} label="From" onChange={(event) => setYearFrom(event.target.value)}><MenuItem value="">First</MenuItem>{years.map((year) => <MenuItem key={year} value={String(year)}>{year}</MenuItem>)}</Select></FormControl>
      <FormControl size="small" sx={{ minWidth: 120 }}><InputLabel>To</InputLabel><Select value={yearTo} label="To" onChange={(event) => setYearTo(event.target.value)}><MenuItem value="">Latest</MenuItem>{years.map((year) => <MenuItem key={year} value={String(year)}>{year}</MenuItem>)}</Select></FormControl>
      <FormControl size="small" sx={{ minWidth: 120 }}><InputLabel>Years</InputLabel><Select value={horizon} label="Years" onChange={(event) => setHorizon(Number(event.target.value))}>{[1, 2, 3].map((value) => <MenuItem key={value} value={value}>{value}</MenuItem>)}</Select></FormControl>
      <FormControl size="small" sx={{ minWidth: 130 }}><InputLabel>Method</InputLabel><Select value={method} label="Method" onChange={(event) => setMethod(event.target.value as 'LINEAR' | 'CAGR')}><MenuItem value="LINEAR">Linear</MenuItem><MenuItem value="CAGR">CAGR</MenuItem></Select></FormControl>
    </Stack></CardContent></Card>
    <Card><CardContent><Typography variant="h3" sx={{ mb: 2 }}>{result.data ? `${result.data.bank_name} · ${result.data.metric_name}` : 'Historical and forecast trend'}</Typography>
      {result.data?.warning ? <Alert severity="warning" sx={{ mb: 2 }}>{result.data.warning}</Alert> : null}
      <SimpleLineChart valueLabel={result.data?.unit_code} series={[{ label: 'Historical', points: historical.map((point) => ({ ...point, calendar_system: 'ETHIOPIAN' })) }, { label: 'Forecast', color: '#ef6c00', points: projected.length && historical.length ? [historical.at(-1)!, ...projected].map((point) => ({ ...point, calendar_system: 'ETHIOPIAN' })) : [] }]} />
    </CardContent></Card>
  </>;
}
