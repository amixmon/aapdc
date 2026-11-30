import {
  AccountBalanceOutlined,
  CheckCircleOutlineRounded,
  DescriptionOutlined,
  DownloadRounded,
  GridOnOutlined,
  InsightsOutlined,
  TableViewOutlined,
} from '@mui/icons-material';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Divider,
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  Typography,
} from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useMemo, useState } from 'react';

import { banklyticsApi } from '../../../shared/api/banklyticsApi';
import type {
  QualityConfidence,
  ReportFilters,
  ReportFormat,
} from '../../../shared/api/backend.types';
import { MetricCard } from '../../../shared/components/MetricCard';
import { PageHeader } from '../../../shared/components/PageHeader';
import { formatNumber } from '../../../shared/utils/format';

const formats: Array<{
  format: ReportFormat;
  label: string;
  icon: typeof DownloadRounded;
}> = [
  { format: 'csv', label: 'CSV', icon: TableViewOutlined },
  { format: 'xlsx', label: 'Excel', icon: GridOnOutlined },
  { format: 'pdf', label: 'PDF summary', icon: DescriptionOutlined },
];

function saveDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

export function ReportsPage() {
  const [bankId, setBankId] = useState('');
  const [yearFrom, setYearFrom] = useState('');
  const [yearTo, setYearTo] = useState('');
  const [metricCode, setMetricCode] = useState('');
  const [confidence, setConfidence] = useState('');
  const queryClient = useQueryClient();

  const filters = useMemo<ReportFilters>(
    () => ({
      bank_id: bankId || undefined,
      year_from: yearFrom ? Number(yearFrom) : undefined,
      year_to: yearTo ? Number(yearTo) : undefined,
      metric_code: metricCode || undefined,
      confidence: (confidence || undefined) as QualityConfidence | undefined,
    }),
    [bankId, confidence, metricCode, yearFrom, yearTo],
  );

  const banksQuery = useQuery({
    queryKey: ['banks', 'reports'],
    queryFn: () => banklyticsApi.banks.list(),
  });
  const metricsQuery = useQuery({
    queryKey: ['metrics', 'reports'],
    queryFn: () => banklyticsApi.catalogs.metrics(),
  });
  const yearsQuery = useQuery({
    queryKey: ['analytics', 'reports', 'years'],
    queryFn: () => banklyticsApi.analytics.dashboard(),
  });
  const summaryQuery = useQuery({
    queryKey: ['reports', 'summary', filters],
    queryFn: () => banklyticsApi.reports.summary(filters),
  });
  const historyQuery = useQuery({
    queryKey: ['reports', 'history'],
    queryFn: () => banklyticsApi.reports.history(),
  });
  const downloadMutation = useMutation({
    mutationFn: (format: ReportFormat) => banklyticsApi.reports.download(format, filters),
    onSuccess: ({ blob, filename }) => {
      saveDownload(blob, filename);
      void queryClient.invalidateQueries({ queryKey: ['reports', 'history'] });
    },
  });

  const years = yearsQuery.data?.available_years ?? [];
  const summary = summaryQuery.data;
  const error =
    banksQuery.error ??
    metricsQuery.error ??
    yearsQuery.error ??
    summaryQuery.error ??
    historyQuery.error ??
    downloadMutation.error;

  const handleYearFrom = (value: string) => {
    setYearFrom(value);
    if (value && yearTo && Number(value) > Number(yearTo)) setYearTo(value);
  };

  const handleYearTo = (value: string) => {
    setYearTo(value);
    if (value && yearFrom && Number(value) < Number(yearFrom)) setYearFrom(value);
  };

  return (
    <>
      <PageHeader
        eyebrow="Official outputs"
        title="Reports"
        description="Filter current approved banking statistics and export the complete result."
      />
      {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}

      <Card sx={{ mb: 2.5 }}>
        <CardContent>
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={1.25}>
            <FormControl size="small" sx={{ minWidth: 220 }}>
              <InputLabel>Bank</InputLabel>
              <Select value={bankId} label="Bank" onChange={(event) => setBankId(event.target.value)}>
                <MenuItem value="">All banks</MenuItem>
                {(banksQuery.data?.data ?? []).map((bank) => <MenuItem key={bank.id} value={bank.id}>{bank.name_en}</MenuItem>)}
              </Select>
            </FormControl>
            <FormControl size="small" sx={{ minWidth: 135 }}>
              <InputLabel>From year</InputLabel>
              <Select value={yearFrom} label="From year" onChange={(event) => handleYearFrom(String(event.target.value))}>
                <MenuItem value="">First</MenuItem>
                {years.map((year) => <MenuItem key={year} value={String(year)}>{year} E.C.</MenuItem>)}
              </Select>
            </FormControl>
            <FormControl size="small" sx={{ minWidth: 135 }}>
              <InputLabel>To year</InputLabel>
              <Select value={yearTo} label="To year" onChange={(event) => handleYearTo(String(event.target.value))}>
                <MenuItem value="">Latest</MenuItem>
                {years.map((year) => <MenuItem key={year} value={String(year)}>{year} E.C.</MenuItem>)}
              </Select>
            </FormControl>
            <FormControl size="small" sx={{ minWidth: 210 }}>
              <InputLabel>Metric</InputLabel>
              <Select value={metricCode} label="Metric" onChange={(event) => setMetricCode(event.target.value)}>
                <MenuItem value="">All metrics</MenuItem>
                {(metricsQuery.data ?? []).map((metric) => <MenuItem key={metric.code} value={metric.code}>{metric.name_en}</MenuItem>)}
              </Select>
            </FormControl>
            <FormControl size="small" sx={{ minWidth: 150 }}>
              <InputLabel>Confidence</InputLabel>
              <Select value={confidence} label="Confidence" onChange={(event) => setConfidence(event.target.value)}>
                <MenuItem value="">All levels</MenuItem>
                <MenuItem value="HIGH">High</MenuItem>
                <MenuItem value="MEDIUM">Medium</MenuItem>
                <MenuItem value="LOW">Low</MenuItem>
              </Select>
            </FormControl>
          </Stack>
        </CardContent>
      </Card>

      <Grid container spacing={2} sx={{ mb: 2.5 }}>
        <Grid size={{ xs: 12, sm: 6, xl: 3 }}><MetricCard label="Approved records" value={formatNumber(summary?.approved_records ?? 0)} detail="complete export rows" icon={<CheckCircleOutlineRounded />} /></Grid>
        <Grid size={{ xs: 12, sm: 6, xl: 3 }}><MetricCard label="Banks" value={String(summary?.banks ?? 0)} detail="in selected scope" icon={<AccountBalanceOutlined />} /></Grid>
        <Grid size={{ xs: 12, sm: 6, xl: 3 }}><MetricCard label="Metrics" value={String(summary?.metrics ?? 0)} detail="reported indicators" icon={<InsightsOutlined />} /></Grid>
        <Grid size={{ xs: 12, sm: 6, xl: 3 }}><MetricCard label="Sources" value={String(summary?.sources ?? 0)} detail="traceable references" icon={<DescriptionOutlined />} /></Grid>
      </Grid>

      <Grid container spacing={2.5}>
        <Grid size={{ xs: 12, lg: 7 }}>
          <Card>
            <CardContent>
              <Typography variant="h3">Download report</Typography>
              <Typography color="text.secondary" sx={{ mt: 0.5, mb: 2.5 }}>
                CSV and Excel contain every matching row. PDF provides a concise branded summary.
              </Typography>
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1}>
                {formats.map(({ format, label, icon: Icon }) => (
                  <Button
                    key={format}
                    variant={format === 'pdf' ? 'contained' : 'outlined'}
                    startIcon={<Icon />}
                    disabled={!summary?.approved_records || downloadMutation.isPending}
                    onClick={() => downloadMutation.mutate(format)}
                  >
                    {downloadMutation.isPending && downloadMutation.variables === format
                      ? 'Preparing…'
                      : `Download ${label}`}
                  </Button>
                ))}
              </Stack>
              <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 2 }}>
                Exports include bank, period, metric, value, unit, source, confidence, version and approval date.
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid size={{ xs: 12, lg: 5 }}>
          <Card>
            <CardContent>
              <Typography variant="h3" sx={{ mb: 2 }}>Recent exports</Typography>
              {(historyQuery.data ?? []).length ? (
                <Stack divider={<Divider flexItem />}>
                  {(historyQuery.data ?? []).slice(0, 5).map((item) => (
                    <Box key={item.id} sx={{ py: 1.25 }}>
                      <Stack direction="row" sx={{ justifyContent: 'space-between', gap: 2 }}>
                        <Typography variant="body2" sx={{ fontWeight: 700 }}>{item.format}</Typography>
                        <Typography variant="caption" color="text.secondary">
                          {new Date(item.generated_at).toLocaleString()}
                        </Typography>
                      </Stack>
                      <Typography variant="body2" color="text.secondary">
                        {formatNumber(item.record_count)} approved records
                      </Typography>
                    </Box>
                  ))}
                </Stack>
              ) : (
                <Typography variant="body2" color="text.secondary">No reports have been exported yet.</Typography>
              )}
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </>
  );
}
