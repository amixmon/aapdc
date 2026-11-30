import {
  AccountBalanceRounded,
  CheckCircleOutlineRounded,
  ErrorOutlineRounded,
  FactCheckRounded,
} from '@mui/icons-material';
import {
  Alert,
  Box,
  Card,
  CardContent,
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  Typography,
} from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useMemo, useState } from 'react';

import { banklyticsApi } from '../../../shared/api/banklyticsApi';
import type { MetricSeries } from '../../../shared/api/backend.types';
import { MetricCard } from '../../../shared/components/MetricCard';
import { PageHeader } from '../../../shared/components/PageHeader';
import { SimpleLineChart } from '../../../shared/components/SimpleLineChart';
import { formatNumber, formatValue } from '../../../shared/utils/format';

const performanceCodes = ['TOTAL_REVENUE', 'TOTAL_EXPENSE', 'PROFIT_BEFORE_TAX'];
const positionCodes = ['CUSTOMER_DEPOSITS', 'TOTAL_CAPITAL', 'NPL'];

function selectSeries(series: MetricSeries[], codes: string[]) {
  return series
    .filter((item) => codes.includes(item.metric_code))
    .map((item) => ({ label: item.metric_name, points: item.points }));
}

export function DashboardPage() {
  const [bankId, setBankId] = useState('');
  const [yearFrom, setYearFrom] = useState('');
  const [yearTo, setYearTo] = useState('');
  const [rankingCode, setRankingCode] = useState('TOTAL_REVENUE');
  const [rankingYear, setRankingYear] = useState('');

  const banksQuery = useQuery({
    queryKey: ['banks', 'dashboard'],
    queryFn: () => banklyticsApi.banks.list(),
  });
  const yearsQuery = useQuery({
    queryKey: ['analytics', 'dashboard', 'available-years'],
    queryFn: () => banklyticsApi.analytics.dashboard(),
  });
  const years = yearsQuery.data?.available_years ?? [];
  const rankingYears = years.filter(
    (year) =>
      (!yearFrom || year >= Number(yearFrom)) &&
      (!yearTo || year <= Number(yearTo)),
  );
  const selectedRankingYear = rankingYears.includes(Number(rankingYear))
    ? rankingYear
    : String(rankingYears.at(-1) ?? '');
  const analyticsQuery = useQuery({
    queryKey: ['analytics', 'dashboard', bankId, yearFrom, yearTo, selectedRankingYear],
    queryFn: () =>
      banklyticsApi.analytics.dashboard({
        bank_id: bankId || undefined,
        year_from: yearFrom ? Number(yearFrom) : undefined,
        year_to: yearTo ? Number(yearTo) : undefined,
        ranking_year: selectedRankingYear ? Number(selectedRankingYear) : undefined,
      }),
  });

  const data = analyticsQuery.data;
  const rankingOptions = data?.rankings ?? [];
  const selectedRankingCode = rankingOptions.some((item) => item.metric_code === rankingCode)
    ? rankingCode
    : (rankingOptions[0]?.metric_code ?? '');
  const ranking = rankingOptions.find((item) => item.metric_code === selectedRankingCode);
  const latestYear = data?.available_years.at(-1);
  const leastComplete = useMemo(
    () =>
      [...(data?.completeness.cells ?? [])]
        .filter((cell) => cell.year === latestYear)
        .sort((first, second) => first.percentage - second.percentage)
        .slice(0, 8),
    [data?.completeness.cells, latestYear],
  );
  const error = banksQuery.error ?? yearsQuery.error ?? analyticsQuery.error;
  const branches = data?.branch_distribution;
  const branchParts = (branches?.addis_ababa ?? 0) + (branches?.regional ?? 0);
  const addisShare = branchParts ? ((branches?.addis_ababa ?? 0) / branchParts) * 100 : 0;

  const handleYearFrom = (value: string) => {
    setYearFrom(value);
    if (value && yearTo && Number(value) > Number(yearTo)) {
      setYearTo(value);
    }
  };

  const handleYearTo = (value: string) => {
    setYearTo(value);
    if (value && yearFrom && Number(value) < Number(yearFrom)) {
      setYearFrom(value);
    }
  };

  return (
    <>
      <PageHeader
        eyebrow="Verified intelligence"
        title="Analytics dashboard"
        description="Industry totals, trends, rankings, branch distribution and data coverage from current approved values."
      />
      {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}

      <Stack direction={{ xs: 'column', md: 'row' }} spacing={1.5} sx={{ mb: 2.5 }}>
        <FormControl size="small" sx={{ minWidth: 240 }}>
          <InputLabel>Bank</InputLabel>
          <Select value={bankId} label="Bank" onChange={(event) => setBankId(event.target.value)}>
            <MenuItem value="">All banks</MenuItem>
            {(banksQuery.data?.data ?? []).map((bank) => <MenuItem key={bank.id} value={bank.id}>{bank.name_en}</MenuItem>)}
          </Select>
        </FormControl>
        <FormControl size="small" sx={{ minWidth: 150 }}>
          <InputLabel>From year</InputLabel>
          <Select value={yearFrom} label="From year" onChange={(event) => handleYearFrom(String(event.target.value))}>
            <MenuItem value="">First available</MenuItem>
            {years.map((year) => <MenuItem key={year} value={String(year)}>{year} E.C.</MenuItem>)}
          </Select>
        </FormControl>
        <FormControl size="small" sx={{ minWidth: 150 }}>
          <InputLabel>To year</InputLabel>
          <Select value={yearTo} label="To year" onChange={(event) => handleYearTo(String(event.target.value))}>
            <MenuItem value="">Latest available</MenuItem>
            {years.map((year) => <MenuItem key={year} value={String(year)}>{year} E.C.</MenuItem>)}
          </Select>
        </FormControl>
      </Stack>

      <Grid container spacing={2} sx={{ mb: 2.5 }}>
        <Grid size={{ xs: 12, sm: 6, xl: 3 }}><MetricCard label="Banks reporting" value={String(data?.kpis.banks_with_verified_data ?? 0)} detail={`of ${data?.kpis.total_banks ?? 0} selected banks`} icon={<AccountBalanceRounded />} /></Grid>
        <Grid size={{ xs: 12, sm: 6, xl: 3 }}><MetricCard label="Verified values" value={formatNumber(data?.kpis.current_verified_records ?? 0)} detail="current approved revisions" tone="success" icon={<CheckCircleOutlineRounded />} /></Grid>
        <Grid size={{ xs: 12, sm: 6, xl: 3 }}><MetricCard label="Core completeness" value={`${(data?.completeness.percentage ?? 0).toFixed(1)}%`} detail={`${data?.completeness.observed ?? 0} of ${data?.completeness.expected ?? 0} expected`} icon={<FactCheckRounded />} /></Grid>
        <Grid size={{ xs: 12, sm: 6, xl: 3 }}><MetricCard label="Low confidence" value={formatNumber(data?.kpis.low_confidence_records ?? 0)} detail="visible but flagged" tone="warning" icon={<ErrorOutlineRounded />} /></Grid>
      </Grid>

      <Grid container spacing={2.5}>
        <Grid size={{ xs: 12, xl: 6 }}><Card><CardContent><Typography variant="h3">Revenue, expense and profit</Typography><Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>Industry totals by Ethiopian reporting year</Typography><SimpleLineChart series={selectSeries(data?.metric_trends ?? [], performanceCodes)} valueLabel="ETB" /></CardContent></Card></Grid>
        <Grid size={{ xs: 12, xl: 6 }}><Card><CardContent><Typography variant="h3">Deposits, capital and NPL</Typography><Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>Balance and asset-quality movement</Typography><SimpleLineChart series={selectSeries(data?.metric_trends ?? [], positionCodes)} valueLabel="ETB" /></CardContent></Card></Grid>

        <Grid size={{ xs: 12, lg: 7 }}><Card><CardContent><Stack direction={{ xs: 'column', md: 'row' }} spacing={1.5} sx={{ justifyContent: 'space-between', alignItems: { xs: 'stretch', md: 'center' }, mb: 2 }}><Box><Typography variant="h3">Bank ranking</Typography><Typography variant="body2" color="text.secondary">Ranking for {selectedRankingYear || 'the latest year'} E.C.</Typography></Box><Stack direction={{ xs: 'column', sm: 'row' }} spacing={1}><FormControl size="small" sx={{ minWidth: 130 }}><InputLabel>Year</InputLabel><Select value={selectedRankingYear} label="Year" onChange={(event) => setRankingYear(String(event.target.value))}>{rankingYears.map((year) => <MenuItem key={year} value={String(year)}>{year} E.C.</MenuItem>)}</Select></FormControl><FormControl size="small" sx={{ minWidth: 210 }}><InputLabel>Metric</InputLabel><Select value={selectedRankingCode} label="Metric" onChange={(event) => setRankingCode(event.target.value)}>{rankingOptions.map((item) => <MenuItem key={item.metric_code} value={item.metric_code}>{item.metric_name}</MenuItem>)}</Select></FormControl></Stack></Stack><Stack spacing={1.25}>{(ranking?.entries ?? []).slice(0, 8).map((entry, index) => { const maximum = ranking?.entries[0]?.value || 1; return <Box key={entry.bank_id}><Stack direction="row" sx={{ justifyContent: 'space-between', mb: 0.5 }}><Typography variant="body2" sx={{ fontWeight: 650 }}>{index + 1}. {entry.bank_name}</Typography><Typography variant="body2">{formatValue(entry.value, ranking?.unit_code)}</Typography></Stack><Box sx={{ height: 7, bgcolor: 'action.hover', borderRadius: 4 }}><Box sx={{ width: `${Math.max((entry.value / maximum) * 100, 2)}%`, height: '100%', bgcolor: 'primary.main', borderRadius: 4 }} /></Box></Box>; })}</Stack></CardContent></Card></Grid>

        <Grid size={{ xs: 12, lg: 5 }}><Card><CardContent><Typography variant="h3">Branch distribution</Typography><Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>Latest records from {branches?.banks_reporting ?? 0} banks</Typography><Stack direction="row" sx={{ justifyContent: 'space-between', mb: 1 }}><Typography>Addis Ababa</Typography><Typography sx={{ fontWeight: 700 }}>{formatNumber(branches?.addis_ababa ?? 0)}</Typography></Stack><Box sx={{ height: 14, bgcolor: 'action.hover', borderRadius: 7, overflow: 'hidden', mb: 2 }}><Box sx={{ width: `${addisShare}%`, height: '100%', bgcolor: 'primary.main' }} /></Box><Stack direction="row" sx={{ justifyContent: 'space-between', mb: 1 }}><Typography>Regional</Typography><Typography sx={{ fontWeight: 700 }}>{formatNumber(branches?.regional ?? 0)}</Typography></Stack><Box sx={{ height: 14, bgcolor: 'action.hover', borderRadius: 7, overflow: 'hidden' }}><Box sx={{ width: `${100 - addisShare}%`, height: '100%', bgcolor: 'secondary.main' }} /></Box><Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 2 }}>Reported nationwide total: {formatNumber(branches?.nationwide ?? 0)}</Typography></CardContent></Card></Grid>

        <Grid size={{ xs: 12, lg: 7 }}><Card><CardContent><Typography variant="h3">Latest-year completeness</Typography><Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>Banks with the largest gaps across six core metrics</Typography><Stack spacing={1.25}>{leastComplete.map((cell) => <Stack key={`${cell.bank_id}-${cell.year}`} direction="row" sx={{ alignItems: 'center', gap: 1.5 }}><Typography variant="body2" sx={{ width: 180 }} noWrap>{cell.bank_name}</Typography><Box sx={{ flex: 1, height: 8, bgcolor: 'action.hover', borderRadius: 4 }}><Box sx={{ width: `${cell.percentage}%`, height: '100%', bgcolor: cell.percentage >= 80 ? 'success.main' : 'warning.main', borderRadius: 4 }} /></Box><Typography variant="caption" sx={{ width: 72, textAlign: 'right' }}>{cell.observed}/{cell.expected}</Typography></Stack>)}</Stack></CardContent></Card></Grid>
        <Grid size={{ xs: 12, lg: 5 }}><Card><CardContent><Typography variant="h3" sx={{ mb: 2 }}>Automatic observations</Typography><Stack spacing={1.5}>{(data?.observations ?? []).map((observation) => <Typography key={observation} variant="body2" sx={{ pl: 1.5, borderLeft: 3, borderColor: 'primary.main' }}>{observation}</Typography>)}</Stack></CardContent></Card></Grid>
      </Grid>
    </>
  );
}
