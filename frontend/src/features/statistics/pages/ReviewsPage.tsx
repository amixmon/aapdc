import { CheckRounded, CloseRounded } from '@mui/icons-material';
import {
  Alert,
  Button,
  Card,
  CardContent,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { banklyticsApi } from '../../../shared/api/banklyticsApi';
import type { Statistic } from '../../../shared/api/backend.types';
import { PageHeader } from '../../../shared/components/PageHeader';
import { formatValue } from '../../../shared/utils/format';

export function ReviewsPage() {
  const queryClient = useQueryClient();
  const [rejecting, setRejecting] = useState<Statistic | null>(null);
  const [reason, setReason] = useState('');
  const reviewQuery = useQuery({
    queryKey: ['statistics', 'reviews'],
    queryFn: () => banklyticsApi.statistics.list({ status: 'NEEDS_REVIEW' }),
  });
  const refresh = () => queryClient.invalidateQueries({ queryKey: ['statistics'] });
  const approve = useMutation({ mutationFn: (id: string) => banklyticsApi.statistics.approve(id), onSuccess: () => void refresh() });
  const reject = useMutation({
    mutationFn: ({ id, reason: rejectionReason }: { id: string; reason: string }) => banklyticsApi.statistics.reject(id, { reason: rejectionReason }),
    onSuccess: () => { setRejecting(null); setReason(''); void refresh(); },
  });
  const error = reviewQuery.error ?? approve.error ?? reject.error;
  const records = reviewQuery.data?.data ?? [];

  return <>
    <PageHeader eyebrow="Review workflow" title="Submitted statistics" description="Compare submitted values with their source before approval or rejection." />
    {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}
    <Card><CardContent sx={{ p: 0 }}><Stack direction="row" sx={{ justifyContent: "space-between", p: 2.5 }}><span><Typography variant="h3">Review queue</Typography><Typography color="text.secondary" variant="body2">{records.length} records awaiting a decision</Typography></span><Chip label="NEEDS REVIEW" color="warning" /></Stack><Table><TableHead><TableRow><TableCell>Period</TableCell><TableCell>Metric</TableCell><TableCell>Value</TableCell><TableCell>Source</TableCell><TableCell>Confidence</TableCell><TableCell align="right">Decision</TableCell></TableRow></TableHead><TableBody>{records.map((record) => <TableRow key={record.id}><TableCell>{record.reporting_period.label}</TableCell><TableCell><Typography sx={{ fontWeight: 700 }}>{record.metric.name_en}</Typography><Typography variant="caption">Version {record.version}</Typography>{record.revised_from_id ? <Typography variant="caption" color="warning.main" sx={{ display: 'block' }}>Worker review request: {record.revision_reason}</Typography> : null}</TableCell><TableCell>{record.is_missing ? 'Not reported' : formatValue(record.value ?? 0, record.unit.code)}</TableCell><TableCell>{record.source?.title ?? 'No source'}</TableCell><TableCell>{record.quality_confidence ?? '—'}</TableCell><TableCell align="right"><Stack direction="row" spacing={1} sx={{ justifyContent: "flex-end" }}><Button size="small" color="inherit" startIcon={<CloseRounded />} onClick={() => setRejecting(record)}>{record.revised_from_id ? 'Send for correction' : 'Reject'}</Button><Button size="small" variant="contained" startIcon={<CheckRounded />} disabled={approve.isPending} onClick={() => approve.mutate(record.id)}>Approve</Button></Stack></TableCell></TableRow>)}{records.length === 0 ? <TableRow><TableCell colSpan={6} align="center" sx={{ py: 7 }}><Typography variant="h3">Queue is clear</Typography><Typography color="text.secondary">No submitted statistics need review.</Typography></TableCell></TableRow> : null}</TableBody></Table></CardContent></Card>
    <Dialog open={Boolean(rejecting)} onClose={() => setRejecting(null)} fullWidth maxWidth="sm"><DialogTitle>Reject statistic</DialogTitle><DialogContent><Typography color="text.secondary" sx={{ mb: 2 }}>Explain what must be corrected. The Data Entry Officer will see this reason.</Typography><TextField fullWidth multiline minRows={3} label="Rejection reason" value={reason} onChange={(e) => setReason(e.target.value)} /></DialogContent><DialogActions><Button onClick={() => setRejecting(null)}>Cancel</Button><Button color="error" variant="contained" disabled={!reason.trim() || reject.isPending} onClick={() => rejecting && reject.mutate({ id: rejecting.id, reason })}>Reject</Button></DialogActions></Dialog>
  </>;
}
