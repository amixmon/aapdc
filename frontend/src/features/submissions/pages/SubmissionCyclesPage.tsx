import { Alert, Button, Card, CardContent, Chip, LinearProgress, Stack, TextField, Typography } from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { useAuth } from '../../auth/context/useAuth';
import { banklyticsApi } from '../../../shared/api/banklyticsApi';
import { PageHeader } from '../../../shared/components/PageHeader';

export function SubmissionCyclesPage() {
  const { session } = useAuth();
  const canManage = session?.user.permissions.includes('cycles:manage') ?? false;
  const [year, setYear] = useState('');
  const [dueDate, setDueDate] = useState('');
  const queryClient = useQueryClient();
  const cycles = useQuery({ queryKey: ['submission-cycles'], queryFn: banklyticsApi.cycles.list });
  const refresh = () => queryClient.invalidateQueries({ queryKey: ['submission-cycles'] });
  const create = useMutation({ mutationFn: () => banklyticsApi.cycles.create({ year: Number(year), calendar_system: 'ETHIOPIAN', due_date: dueDate || null }), onSuccess: () => { setYear(''); setDueDate(''); void refresh(); } });
  const update = useMutation({ mutationFn: ({ id, status }: { id: string; status: 'OPEN' | 'CLOSED' }) => banklyticsApi.cycles.update(id, status), onSuccess: () => void refresh() });
  const remind = useMutation({ mutationFn: banklyticsApi.cycles.remind });
  const error = cycles.error ?? create.error ?? update.error ?? remind.error;
  return <>
    <PageHeader eyebrow="Annual reporting" title="Submission cycles" description="Track required data submission and review by reporting year." />
    {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}
    {canManage ? <Card sx={{ mb: 2 }}><CardContent><Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.25}><TextField size="small" label="Ethiopian year" type="number" value={year} onChange={(event) => setYear(event.target.value)} /><TextField size="small" label="Due date" type="date" value={dueDate} onChange={(event) => setDueDate(event.target.value)} slotProps={{ inputLabel: { shrink: true } }} /><Button variant="contained" disabled={!year || create.isPending} onClick={() => create.mutate()}>Open cycle</Button></Stack></CardContent></Card> : null}
    <Stack spacing={2}>{(cycles.data ?? []).map((cycle) => <Card key={cycle.id}><CardContent>
      <Stack direction="row" sx={{ alignItems: 'center', mb: 2 }}><Typography variant="h3">{cycle.label}</Typography><Chip size="small" label={cycle.status} color={cycle.status === 'OPEN' ? 'success' : 'default'} sx={{ ml: 1 }} /><Typography color="text.secondary" sx={{ ml: 2 }}>{cycle.due_date ? `Due ${cycle.due_date}` : 'No deadline'}</Typography>{canManage ? <Stack direction="row" spacing={1} sx={{ ml: 'auto' }}><Button size="small" onClick={() => remind.mutate(cycle.id)}>Send reminders</Button><Button size="small" variant="outlined" onClick={() => update.mutate({ id: cycle.id, status: cycle.status === 'OPEN' ? 'CLOSED' : 'OPEN' })}>{cycle.status === 'OPEN' ? 'Close' : 'Reopen'}</Button></Stack> : null}</Stack>
      <Stack spacing={1.5}>{cycle.bank_progress.map((bank) => <Stack key={bank.bank_id} direction={{ xs: 'column', md: 'row' }} spacing={1} sx={{ alignItems: { md: 'center' } }}><Typography sx={{ width: 240 }}>{bank.bank_name}</Typography><LinearProgress variant="determinate" value={bank.percentage} sx={{ flex: 1, minWidth: 160 }} /><Typography sx={{ width: 90 }}>{Math.round(bank.percentage)}%</Typography><Chip size="small" label={bank.state} color={bank.state === 'REVIEWED' ? 'primary' : bank.state === 'SUBMITTED' ? 'success' : 'default'} /></Stack>)}</Stack>
    </CardContent></Card>)}</Stack>
  </>;
}
