import { AddRounded, EditRounded, ReplayRounded, SendRounded, SourceRounded } from '@mui/icons-material';
import {
  Alert,
  Button,
  Card,
  CardContent,
  Checkbox,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControl,
  FormControlLabel,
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
  TextField,
  Typography,
} from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useMemo, useState } from 'react';

import { useAuth } from '../../auth/context/useAuth';
import { banklyticsApi } from '../../../shared/api/banklyticsApi';
import { PageHeader } from '../../../shared/components/PageHeader';
import type { Statistic } from '../../../shared/api/backend.types';
import { formatValue } from '../../../shared/utils/format';

export function DataEntryPage() {
  const { session } = useAuth();
  const queryClient = useQueryClient();
  const [bankId, setBankId] = useState('');
  const [year, setYear] = useState('2017');
  const [calendar, setCalendar] = useState('ETHIOPIAN');
  const [metricCode, setMetricCode] = useState('');
  const [value, setValue] = useState('');
  const [unitCode, setUnitCode] = useState('');
  const [currencyCode, setCurrencyCode] = useState('ETB');
  const [sourceId, setSourceId] = useState('');
  const [confidence, setConfidence] = useState('MEDIUM');
  const [notes, setNotes] = useState('');
  const [isMissing, setIsMissing] = useState(false);
  const [sourceDialog, setSourceDialog] = useState(false);
  const [sourceTitle, setSourceTitle] = useState('');
  const [sourceType, setSourceType] = useState('MANUAL_ENTRY');
  const [revisionTarget, setRevisionTarget] = useState<Statistic | null>(null);
  const [revisionReason, setRevisionReason] = useState('');
  const [editing, setEditing] = useState<Statistic | null>(null);
  const [editValue, setEditValue] = useState('');
  const [editMissing, setEditMissing] = useState(false);
  const [editSourceId, setEditSourceId] = useState('');
  const [editConfidence, setEditConfidence] = useState('MEDIUM');
  const [editNotes, setEditNotes] = useState('');

  const banksQuery = useQuery({ queryKey: ['banks', 'entry'], queryFn: () => banklyticsApi.banks.list() });
  const metricsQuery = useQuery({ queryKey: ['metrics'], queryFn: banklyticsApi.catalogs.metrics });
  const unitsQuery = useQuery({ queryKey: ['units'], queryFn: banklyticsApi.catalogs.units });
  const sourcesQuery = useQuery({ queryKey: ['sources'], queryFn: banklyticsApi.sources.list });
  const draftsQuery = useQuery({ queryKey: ['statistics', 'entry'], queryFn: () => banklyticsApi.statistics.list() });
  const approvedQuery = useQuery({ queryKey: ['statistics', 'approved'], queryFn: () => banklyticsApi.statistics.list({ current_verified_only: true }) });
  const selectedMetric = metricsQuery.data?.find((metric) => metric.code === metricCode);
  const compatibleUnits = useMemo(
    () => (unitsQuery.data ?? []).filter((unit) => !selectedMetric || unit.category === selectedMetric.default_unit.category),
    [selectedMetric, unitsQuery.data],
  );
  const compatibleSources = (sourcesQuery.data?.data ?? []).filter(
    (source) => source.bank_id === null || !bankId || source.bank_id === bankId,
  );
  const ownOpenRecords = (draftsQuery.data?.data ?? []).filter(
    (record) => (record.created_by_id === session?.user.id || Boolean(record.revised_from_id)) && ['DRAFT', 'REJECTED'].includes(record.status),
  );
  const approvedRecords = approvedQuery.data?.data ?? [];
  const bankNames = useMemo(
    () => new Map((banksQuery.data?.data ?? []).map((bank) => [bank.id, bank.name_en])),
    [banksQuery.data],
  );

  const openEditor = (record: Statistic) => {
    setEditing(record);
    setEditValue(record.value ?? '');
    setEditMissing(record.is_missing);
    setEditSourceId(record.source?.id ?? '');
    setEditConfidence(record.quality_confidence ?? 'MEDIUM');
    setEditNotes(record.notes ?? '');
  };

  const createStatistic = useMutation({
    mutationFn: () => banklyticsApi.statistics.create({
      bank_id: bankId, year: Number(year), calendar_system: calendar, metric_code: metricCode,
      value: isMissing ? null : value, is_missing: isMissing, unit_code: unitCode || undefined,
      currency_code: selectedMetric?.value_type === 'MONEY' ? currencyCode : undefined,
      source_id: sourceId || null, quality_confidence: confidence, notes: notes || null,
    }),
    onSuccess: () => {
      setValue(''); setNotes(''); setIsMissing(false);
      void queryClient.invalidateQueries({ queryKey: ['statistics'] });
    },
  });
  const createSource = useMutation({
    mutationFn: () => banklyticsApi.sources.create({ source_type: sourceType, title: sourceTitle }),
    onSuccess: (source) => {
      setSourceId(source.id); setSourceDialog(false); setSourceTitle('');
      void queryClient.invalidateQueries({ queryKey: ['sources'] });
    },
  });
  const submitStatistic = useMutation({
    mutationFn: banklyticsApi.statistics.submit,
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['statistics'] }),
  });
  const createRevision = useMutation({
    mutationFn: () => banklyticsApi.statistics.createRevision(revisionTarget!.id, revisionReason),
    onSuccess: (revision) => {
      setRevisionTarget(null); setRevisionReason(''); openEditor(revision);
      void queryClient.invalidateQueries({ queryKey: ['statistics'] });
    },
  });
  const updateStatistic = useMutation({
    mutationFn: () => banklyticsApi.statistics.update(editing!.id, {
      value: editMissing ? null : editValue,
      is_missing: editMissing,
      source_id: editSourceId || null,
      quality_confidence: editConfidence,
      notes: editNotes || null,
    }),
    onSuccess: () => {
      setEditing(null);
      void queryClient.invalidateQueries({ queryKey: ['statistics'] });
    },
  });
  const error = banksQuery.error ?? metricsQuery.error ?? unitsQuery.error ?? sourcesQuery.error ?? draftsQuery.error ?? approvedQuery.error ?? createStatistic.error ?? createSource.error ?? submitStatistic.error ?? createRevision.error ?? updateStatistic.error;

  return (
    <>
      <PageHeader eyebrow="Data workflow" title="Yearly data entry" description="Create source-tracked statistics in canonical units and submit drafts for review." actions={<Button startIcon={<SourceRounded />} onClick={() => setSourceDialog(true)}>Add source</Button>} />
      {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}
      <Grid container spacing={2.5}>
        <Grid size={{ xs: 12, lg: 5 }}>
          <Card><CardContent><Typography variant="h3" sx={{ mb: 2.5 }}>New statistic</Typography><Stack spacing={2}>
            <FormControl><InputLabel>Bank</InputLabel><Select value={bankId} label="Bank" onChange={(e) => setBankId(e.target.value)}>{(banksQuery.data?.data ?? []).map((bank) => <MenuItem key={bank.id} value={bank.id}>{bank.name_en}</MenuItem>)}</Select></FormControl>
            <Stack direction="row" spacing={2}><TextField fullWidth label="Year" type="number" value={year} onChange={(e) => setYear(e.target.value)} /><FormControl fullWidth><InputLabel>Calendar</InputLabel><Select value={calendar} label="Calendar" onChange={(e) => setCalendar(e.target.value)}><MenuItem value="ETHIOPIAN">Ethiopian</MenuItem><MenuItem value="GREGORIAN">Gregorian</MenuItem></Select></FormControl></Stack>
            <FormControl><InputLabel>Metric</InputLabel><Select value={metricCode} label="Metric" onChange={(e) => { const code = e.target.value; setMetricCode(code); const metric = metricsQuery.data?.find((item) => item.code === code); setUnitCode(metric?.default_unit.code ?? ''); setCurrencyCode(metric?.default_currency?.code ?? ''); }}>{(metricsQuery.data ?? []).filter((metric) => metric.is_active).map((metric) => <MenuItem key={metric.id} value={metric.code}>{metric.name_en}</MenuItem>)}</Select></FormControl>
            <FormControlLabel control={<Checkbox checked={isMissing} onChange={(e) => setIsMissing(e.target.checked)} />} label="Value was not reported" />
            {!isMissing ? <Stack direction="row" spacing={2}><TextField fullWidth label="Value" value={value} onChange={(e) => setValue(e.target.value)} /><FormControl fullWidth><InputLabel>Input unit</InputLabel><Select value={unitCode} label="Input unit" onChange={(e) => setUnitCode(e.target.value)}>{compatibleUnits.map((unit) => <MenuItem key={unit.id} value={unit.code}>{unit.name_en}</MenuItem>)}</Select></FormControl></Stack> : null}
            {selectedMetric?.value_type === 'MONEY' ? <TextField label="Currency" value={currencyCode} onChange={(e) => setCurrencyCode(e.target.value.toUpperCase())} /> : null}
            <FormControl><InputLabel>Source</InputLabel><Select value={sourceId} label="Source" onChange={(e) => setSourceId(e.target.value)}><MenuItem value="">No source selected</MenuItem>{compatibleSources.map((source) => <MenuItem key={source.id} value={source.id}>{source.title}{source.document_name ? ` · v${source.document_version}` : ''}</MenuItem>)}</Select></FormControl>
            <FormControl><InputLabel>Confidence</InputLabel><Select value={confidence} label="Confidence" onChange={(e) => setConfidence(e.target.value)}><MenuItem value="LOW">Low</MenuItem><MenuItem value="MEDIUM">Medium</MenuItem><MenuItem value="HIGH">High</MenuItem></Select></FormControl>
            <TextField label={isMissing ? 'Reason value is missing' : 'Notes'} multiline minRows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
            <Button variant="contained" startIcon={<AddRounded />} disabled={!bankId || !metricCode || (!isMissing && !value) || (isMissing && !notes) || createStatistic.isPending} onClick={() => createStatistic.mutate()}>Save draft</Button>
          </Stack></CardContent></Card>
        </Grid>
        <Grid size={{ xs: 12, lg: 7 }}><Stack spacing={2.5}>
          <Card><CardContent sx={{ p: 0 }}><Stack sx={{ p: 2.5 }}><Typography variant="h3">My open records</Typography><Typography variant="body2" color="text.secondary">Edit corrections and drafts before sending them to an independent reviewer.</Typography></Stack><Table><TableHead><TableRow><TableCell>Period</TableCell><TableCell>Metric</TableCell><TableCell>Value</TableCell><TableCell>Status</TableCell><TableCell align="right">Action</TableCell></TableRow></TableHead><TableBody>{ownOpenRecords.map((record) => <TableRow key={record.id}><TableCell>{record.reporting_period.label}</TableCell><TableCell><Typography sx={{ fontWeight: 700 }}>{record.metric.name_en}</Typography>{record.revised_from_id ? <Typography variant="caption" color="text.secondary">Correction version {record.version} · {record.revision_reason}</Typography> : null}</TableCell><TableCell>{record.is_missing ? 'Missing' : formatValue(record.value ?? 0, record.unit.code)}</TableCell><TableCell><Chip size="small" label={record.status.replaceAll('_',' ')} color={record.status === 'REJECTED' ? 'error' : 'default'} /></TableCell><TableCell align="right"><Stack direction="row" spacing={1} sx={{ justifyContent: 'flex-end' }}><Button size="small" color="inherit" startIcon={<EditRounded />} onClick={() => openEditor(record)}>Edit</Button><Button size="small" variant="outlined" startIcon={<SendRounded />} disabled={!['DRAFT', 'REJECTED'].includes(record.status) || submitStatistic.isPending} onClick={() => submitStatistic.mutate(record.id)}>Submit</Button></Stack></TableCell></TableRow>)}{ownOpenRecords.length === 0 ? <TableRow><TableCell colSpan={5} align="center" sx={{ py: 5 }}><Typography color="text.secondary">No open drafts or corrections.</Typography></TableCell></TableRow> : null}</TableBody></Table></CardContent></Card>
          <Card><CardContent sx={{ p: 0 }}><Stack sx={{ p: 2.5 }}><Typography variant="h3">Current approved records</Typography><Typography variant="body2" color="text.secondary">Start a linked correction without removing the value currently used by analytics.</Typography></Stack><Table><TableHead><TableRow><TableCell>Bank</TableCell><TableCell>Period</TableCell><TableCell>Metric</TableCell><TableCell>Version</TableCell><TableCell align="right">Action</TableCell></TableRow></TableHead><TableBody>{approvedRecords.map((record) => <TableRow key={record.id}><TableCell>{bankNames.get(record.bank_id) ?? 'Unknown bank'}</TableCell><TableCell>{record.reporting_period.label}</TableCell><TableCell>{record.metric.name_en}</TableCell><TableCell>v{record.version}</TableCell><TableCell align="right"><Button size="small" variant="outlined" startIcon={<ReplayRounded />} onClick={() => setRevisionTarget(record)}>Start correction</Button></TableCell></TableRow>)}{approvedRecords.length === 0 ? <TableRow><TableCell colSpan={5} align="center" sx={{ py: 5 }}><Typography color="text.secondary">No approved statistics yet.</Typography></TableCell></TableRow> : null}</TableBody></Table></CardContent></Card>
        </Stack></Grid>
      </Grid>
      <Dialog open={sourceDialog} onClose={() => setSourceDialog(false)} fullWidth maxWidth="sm"><DialogTitle>Add statistic source</DialogTitle><DialogContent><Stack spacing={2} sx={{ mt: 1 }}><FormControl><InputLabel>Source type</InputLabel><Select value={sourceType} label="Source type" onChange={(e) => setSourceType(e.target.value)}>{['MANUAL_ENTRY','ANNUAL_REPORT','DOCX','PDF','EXCEL','CSV','OTHER'].map((type) => <MenuItem key={type} value={type}>{type.replaceAll('_',' ')}</MenuItem>)}</Select></FormControl><TextField label="Source title" value={sourceTitle} onChange={(e) => setSourceTitle(e.target.value)} /></Stack></DialogContent><DialogActions><Button onClick={() => setSourceDialog(false)}>Cancel</Button><Button variant="contained" disabled={!sourceTitle.trim() || createSource.isPending} onClick={() => createSource.mutate()}>Save source</Button></DialogActions></Dialog>
      <Dialog open={Boolean(revisionTarget)} onClose={() => setRevisionTarget(null)} fullWidth maxWidth="sm"><DialogTitle>Start approved-data correction</DialogTitle><DialogContent><Stack spacing={2} sx={{ mt: 1 }}><Typography variant="body2" color="text.secondary">A new editable version will be created. The existing approved version remains live until the correction is reviewed and approved.</Typography><TextField autoFocus label="Reason for correction" multiline minRows={3} value={revisionReason} onChange={(event) => setRevisionReason(event.target.value)} /></Stack></DialogContent><DialogActions><Button onClick={() => setRevisionTarget(null)}>Cancel</Button><Button variant="contained" disabled={revisionReason.trim().length < 3 || createRevision.isPending} onClick={() => createRevision.mutate()}>Create correction draft</Button></DialogActions></Dialog>
      <Dialog open={Boolean(editing)} onClose={() => setEditing(null)} fullWidth maxWidth="sm"><DialogTitle>Edit statistic version {editing?.version}</DialogTitle><DialogContent><Stack spacing={2} sx={{ mt: 1 }}><FormControlLabel control={<Checkbox checked={editMissing} onChange={(event) => setEditMissing(event.target.checked)} />} label="Value was not reported" />{!editMissing ? <TextField autoFocus label={`Value (${editing?.unit.code ?? ''})`} value={editValue} onChange={(event) => setEditValue(event.target.value)} /> : null}<FormControl><InputLabel>Source</InputLabel><Select value={editSourceId} label="Source" onChange={(event) => setEditSourceId(event.target.value)}><MenuItem value="">No source selected</MenuItem>{(sourcesQuery.data?.data ?? []).map((source) => <MenuItem key={source.id} value={source.id}>{source.title}</MenuItem>)}</Select></FormControl><FormControl><InputLabel>Confidence</InputLabel><Select value={editConfidence} label="Confidence" onChange={(event) => setEditConfidence(event.target.value)}><MenuItem value="LOW">Low</MenuItem><MenuItem value="MEDIUM">Medium</MenuItem><MenuItem value="HIGH">High</MenuItem></Select></FormControl><TextField label={editMissing ? 'Reason value is missing' : 'Notes'} multiline minRows={3} value={editNotes} onChange={(event) => setEditNotes(event.target.value)} /></Stack></DialogContent><DialogActions><Button onClick={() => setEditing(null)}>Cancel</Button><Button variant="contained" disabled={(!editMissing && !editValue) || (editMissing && !editNotes.trim()) || updateStatistic.isPending} onClick={() => updateStatistic.mutate()}>Save draft</Button></DialogActions></Dialog>
    </>
  );
}
