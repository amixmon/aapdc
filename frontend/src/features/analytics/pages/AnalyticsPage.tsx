import { RateReviewRounded } from '@mui/icons-material';
import {
  Alert,
  Button,
  Card,
  CardContent,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TablePagination,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useMemo, useState } from 'react';

import { banklyticsApi } from '../../../shared/api/banklyticsApi';
import type { PaginationMeta, Statistic } from '../../../shared/api/backend.types';
import { PageHeader } from '../../../shared/components/PageHeader';
import { compactNumber, formatNumber } from '../../../shared/utils/format';

export function AnalyticsPage() {
  const queryClient = useQueryClient();
  const [metricCode, setMetricCode] = useState('');
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(50);
  const [reviewTarget, setReviewTarget] = useState<Statistic | null>(null);
  const [reviewReason, setReviewReason] = useState('');
  const [submittedMessage, setSubmittedMessage] = useState('');

  const banksQuery = useQuery({
    queryKey: ['banks', 'analytics'],
    queryFn: () => banklyticsApi.banks.list(),
  });
  const metricsQuery = useQuery({
    queryKey: ['metrics'],
    queryFn: banklyticsApi.catalogs.metrics,
  });
  const statisticsQuery = useQuery({
    queryKey: ['statistics', 'verified', metricCode, page, pageSize],
    queryFn: () =>
      banklyticsApi.statistics.list({
        metric_code: metricCode || undefined,
        current_verified_only: true,
        page: page + 1,
        page_size: pageSize,
      }),
  });

  const requestReview = useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) =>
      banklyticsApi.statistics.requestReview(id, reason),
    onSuccess: () => {
      setReviewTarget(null);
      setReviewReason('');
      setSubmittedMessage('Review request submitted to the reviewer queue.');
      void queryClient.invalidateQueries({ queryKey: ['statistics', 'reviews'] });
    },
  });

  const records = statisticsQuery.data?.data ?? [];
  const pagination = statisticsQuery.data?.meta.pagination as PaginationMeta | undefined;
  const bankNames = useMemo(
    () => new Map((banksQuery.data?.data ?? []).map((bank) => [bank.id, bank.name_en])),
    [banksQuery.data],
  );
  const numericValues = records
    .filter((record) => !record.is_missing && record.value !== null)
    .map((record) => Number(record.value));
  const average = numericValues.length
    ? numericValues.reduce((sum, value) => sum + value, 0) / numericValues.length
    : 0;
  const error =
    banksQuery.error ?? metricsQuery.error ?? statisticsQuery.error ?? requestReview.error;

  return (
    <>
      <PageHeader
        eyebrow="Intelligence"
        title="Verified data explorer"
        description="Explore approved values and flag anything that needs another review."
      />
      {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}
      {submittedMessage ? (
        <Alert severity="success" onClose={() => setSubmittedMessage('')} sx={{ mb: 2 }}>
          {submittedMessage}
        </Alert>
      ) : null}
      <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ mb: 2.5 }}>
        <FormControl sx={{ minWidth: 300 }}>
          <InputLabel>Metric</InputLabel>
          <Select
            value={metricCode}
            label="Metric"
            onChange={(event) => {
              setMetricCode(event.target.value);
              setPage(0);
            }}
          >
            <MenuItem value="">All metrics</MenuItem>
            {(metricsQuery.data ?? []).map((metric) => (
              <MenuItem key={metric.id} value={metric.code}>{metric.name_en}</MenuItem>
            ))}
          </Select>
        </FormControl>
        <Card sx={{ minWidth: 180 }}>
          <CardContent sx={{ py: 1.5 }}>
            <Typography variant="caption" color="text.secondary">Approved records</Typography>
            <Typography variant="h3">{pagination?.total ?? records.length}</Typography>
          </CardContent>
        </Card>
        <Card sx={{ minWidth: 220 }}>
          <CardContent sx={{ py: 1.5 }}>
            <Typography variant="caption" color="text.secondary">Average on this page</Typography>
            <Typography variant="h3">
              {formatNumber(average)}
            </Typography>
          </CardContent>
        </Card>
      </Stack>
      <Card>
        <CardContent sx={{ p: 0 }}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Bank</TableCell>
                <TableCell>Period</TableCell>
                <TableCell>Metric</TableCell>
                <TableCell align="right">Value</TableCell>
                <TableCell>Unit</TableCell>
                <TableCell>Confidence</TableCell>
                <TableCell align="right">Action</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {records.map((record) => (
                <TableRow key={record.id}>
                  <TableCell>{bankNames.get(record.bank_id) ?? 'Unknown bank'}</TableCell>
                  <TableCell>{record.reporting_period.label}</TableCell>
                  <TableCell>
                    <Typography sx={{ fontWeight: 700 }}>{record.metric.name_en}</Typography>
                    <Typography variant="caption" color="text.secondary">
                      {record.source?.title ?? 'No source'} · v{record.version}
                    </Typography>
                  </TableCell>
                  <TableCell align="right">
                    {record.is_missing ? 'Missing' : compactNumber(record.value ?? 0)}
                  </TableCell>
                  <TableCell>{record.unit.code}</TableCell>
                  <TableCell>{record.quality_confidence ?? '—'}</TableCell>
                  <TableCell align="right">
                    <Button
                      size="small"
                      variant="outlined"
                      startIcon={<RateReviewRounded />}
                      onClick={() => setReviewTarget(record)}
                    >
                      Request review
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <TablePagination
            component="div"
            count={pagination?.total ?? records.length}
            page={page}
            rowsPerPage={pageSize}
            rowsPerPageOptions={[25, 50, 100]}
            onPageChange={(_, nextPage) => setPage(nextPage)}
            onRowsPerPageChange={(event) => {
              setPageSize(Number(event.target.value));
              setPage(0);
            }}
          />
        </CardContent>
      </Card>
      <Dialog
        open={Boolean(reviewTarget)}
        onClose={() => setReviewTarget(null)}
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle>Request another review</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <Typography variant="body2" color="text.secondary">
              Tell the review team what appears incorrect. The approved value remains visible until
              a corrected version is approved.
            </Typography>
            <TextField
              autoFocus
              label="What should be reviewed?"
              multiline
              minRows={3}
              value={reviewReason}
              onChange={(event) => setReviewReason(event.target.value)}
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setReviewTarget(null)}>Cancel</Button>
          <Button
            variant="contained"
            disabled={reviewReason.trim().length < 3 || requestReview.isPending}
            onClick={() =>
              reviewTarget && requestReview.mutate({ id: reviewTarget.id, reason: reviewReason })
            }
          >
            Submit review request
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}
