import { Alert, Card, CardContent, Chip, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { banklyticsApi } from '../../../../shared/api/banklyticsApi';
import { PageHeader } from '../../../../shared/components/PageHeader';

export function AuditPage() {
  const [action, setAction] = useState('');
  const [entityType, setEntityType] = useState('');
  const auditQuery = useQuery({ queryKey: ['audit', action, entityType], queryFn: () => banklyticsApi.audit.list({ action, entity_type: entityType }) });
  return <>
    <PageHeader eyebrow="Administration" title="Audit log" description="Trace security events and every important data change recorded by the API." />
    {auditQuery.error ? <Alert severity="error" sx={{ mb: 2 }}>{auditQuery.error.message}</Alert> : null}
    <Card><CardContent sx={{ p: 0 }}><Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ p: 2.5 }}><TextField label="Action" value={action} onChange={(e) => setAction(e.target.value.toUpperCase())} /><TextField label="Entity type" value={entityType} onChange={(e) => setEntityType(e.target.value)} /></Stack><Table><TableHead><TableRow><TableCell>Time</TableCell><TableCell>Action</TableCell><TableCell>Entity</TableCell><TableCell>Actor</TableCell><TableCell>Reason</TableCell></TableRow></TableHead><TableBody>{(auditQuery.data?.data ?? []).map((entry) => <TableRow key={entry.id}><TableCell>{new Date(entry.occurred_at).toLocaleString()}</TableCell><TableCell><Chip size="small" label={entry.action.replaceAll('_',' ')} /></TableCell><TableCell><Typography variant="body2" sx={{ fontWeight: 700 }}>{entry.entity_type}</Typography><Typography variant="caption" color="text.secondary">{entry.entity_id ?? '—'}</Typography></TableCell><TableCell>{entry.actor_user_id ?? 'System'}</TableCell><TableCell>{entry.reason ?? '—'}</TableCell></TableRow>)}</TableBody></Table></CardContent></Card>
  </>;
}
