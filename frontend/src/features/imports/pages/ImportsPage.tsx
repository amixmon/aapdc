import { Alert, Button, Card, CardContent, Chip, Stack, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useRef, useState } from 'react';

import { banklyticsApi } from '../../../shared/api/banklyticsApi';
import type { ImportBatch } from '../../../shared/api/backend.types';
import { PageHeader } from '../../../shared/components/PageHeader';

export function ImportsPage() {
  const input = useRef<HTMLInputElement>(null);
  const [batch, setBatch] = useState<ImportBatch | null>(null);
  const queryClient = useQueryClient();
  const history = useQuery({ queryKey: ['imports'], queryFn: banklyticsApi.imports.list });
  const preview = useMutation({ mutationFn: banklyticsApi.imports.preview, onSuccess: setBatch });
  const commit = useMutation({ mutationFn: banklyticsApi.imports.commit, onSuccess: (value) => { setBatch(value); void queryClient.invalidateQueries({ queryKey: ['imports'] }); } });
  const downloadErrors = useMutation({ mutationFn: banklyticsApi.imports.errors, onSuccess: ({ blob, filename }) => { const url = URL.createObjectURL(blob); const anchor = document.createElement('a'); anchor.href = url; anchor.download = filename; anchor.click(); URL.revokeObjectURL(url); } });
  const error = history.error ?? preview.error ?? commit.error ?? downloadErrors.error;
  return <>
    <PageHeader eyebrow="Data operations" title="Import data" description="Preview and validate CSV, Excel or DOCX files before creating drafts." actions={<Button variant="contained" onClick={() => input.current?.click()}>Choose file</Button>} />
    <input ref={input} hidden type="file" accept=".csv,.xlsx,.docx" onChange={(event) => { const file = event.target.files?.[0]; if (file) preview.mutate(file); }} />
    {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}
    <Alert severity="info" sx={{ mb: 2 }}>Tabular columns: bank_code, year, metric_code, value, unit_code, calendar_system, confidence, notes.</Alert>
    {batch ? <Card sx={{ mb: 2 }}><CardContent>
      <Stack direction="row" spacing={2} sx={{ alignItems: 'center', mb: 2 }}><Typography variant="h3">{batch.source_name}</Typography><Chip label={`${batch.ready_rows} valid`} color="success" size="small" /><Chip label={`${batch.error_rows} errors`} color={batch.error_rows ? 'error' : 'default'} size="small" />{batch.error_rows ? <Button size="small" onClick={() => downloadErrors.mutate(batch.id)}>Download errors</Button> : null}<Button sx={{ ml: 'auto' }} variant="contained" disabled={!batch.ready_rows || batch.status === 'IMPORTED' || commit.isPending} onClick={() => commit.mutate(batch.id)}>Import valid drafts</Button></Stack>
      <Table size="small"><TableHead><TableRow><TableCell>Row</TableCell><TableCell>Bank</TableCell><TableCell>Year</TableCell><TableCell>Metric</TableCell><TableCell>Value</TableCell><TableCell>Status</TableCell><TableCell>Issues</TableCell></TableRow></TableHead><TableBody>{batch.rows.slice(0, 100).map((row) => <TableRow key={row.id}><TableCell>{row.row_number}</TableCell><TableCell>{row.bank_code}</TableCell><TableCell>{row.raw_year}</TableCell><TableCell>{row.raw_label}</TableCell><TableCell>{row.raw_value} {row.raw_unit}</TableCell><TableCell><Chip size="small" label={row.status} color={row.status === 'ERROR' ? 'error' : row.status === 'IMPORTED' ? 'primary' : 'success'} /></TableCell><TableCell>{row.issues.join('; ') || '—'}</TableCell></TableRow>)}</TableBody></Table>
    </CardContent></Card> : null}
    <Card><CardContent><Typography variant="h3" sx={{ mb: 1.5 }}>Recent imports</Typography><Stack spacing={1}>{(history.data ?? []).map((item) => <Stack key={item.id} direction="row" sx={{ justifyContent: 'space-between' }}><Typography>{item.source_name}</Typography><Typography color="text.secondary">{item.status} · {item.imported_rows}/{item.total_rows}</Typography></Stack>)}</Stack></CardContent></Card>
  </>;
}
