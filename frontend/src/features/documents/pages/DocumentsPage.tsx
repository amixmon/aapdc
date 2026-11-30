import { DownloadRounded, UploadFileRounded } from '@mui/icons-material';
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
  FormControl,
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
import { useEffect, useState } from 'react';

import { useAuth } from '../../auth/context/useAuth';
import { banklyticsApi } from '../../../shared/api/banklyticsApi';
import { PageHeader } from '../../../shared/components/PageHeader';
import { formatNumber } from '../../../shared/utils/format';

function saveDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

export function DocumentsPage() {
  const { session } = useAuth();
  const canUpload = session?.user.permissions.includes('statistics:write') ?? false;
  const [bankId, setBankId] = useState(session?.user.bankId ?? '');
  const [year, setYear] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [uploadBankId, setUploadBankId] = useState(session?.user.bankId ?? '');
  const [uploadYear, setUploadYear] = useState('');
  const [title, setTitle] = useState('');
  const [notes, setNotes] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const queryClient = useQueryClient();
  const banks = useQuery({ queryKey: ['banks', 'documents'], queryFn: () => banklyticsApi.banks.list() });
  const years = useQuery({ queryKey: ['analytics', 'document-years'], queryFn: () => banklyticsApi.analytics.dashboard() });
  useEffect(() => {
    const latest = years.data?.available_years.at(-1);
    if (latest && !year) setYear(String(latest));
    if (latest && !uploadYear) setUploadYear(String(latest));
  }, [uploadYear, year, years.data?.available_years]);
  const documents = useQuery({
    queryKey: ['documents', bankId, year],
    queryFn: () => banklyticsApi.documents.list({ bank_id: bankId || undefined, year: year ? Number(year) : undefined, calendar_system: 'ETHIOPIAN' }),
  });
  const coverage = useQuery({
    queryKey: ['documents', 'coverage', year],
    queryFn: () => banklyticsApi.documents.coverage(Number(year)),
    enabled: Boolean(year),
  });
  const upload = useMutation({
    mutationFn: () => banklyticsApi.documents.upload({ bank_id: uploadBankId, year: Number(uploadYear), calendar_system: 'ETHIOPIAN', title, notes: notes || undefined, file: file! }),
    onSuccess: () => {
      setDialogOpen(false); setTitle(''); setNotes(''); setFile(null);
      void queryClient.invalidateQueries({ queryKey: ['documents'] });
      void queryClient.invalidateQueries({ queryKey: ['sources'] });
    },
  });
  const download = useMutation({ mutationFn: banklyticsApi.documents.download, onSuccess: ({ blob, filename }) => saveDownload(blob, filename) });
  const bankNames = new Map((banks.data?.data ?? []).map((bank) => [bank.id, bank.name_en]));
  const error = banks.error ?? years.error ?? documents.error ?? coverage.error ?? upload.error ?? download.error;
  return <>
    <PageHeader eyebrow="Evidence" title="Source documents" description="Annual reports and supporting files linked to their bank and reporting year." actions={canUpload ? <Button variant="contained" startIcon={<UploadFileRounded />} onClick={() => setDialogOpen(true)}>Upload document</Button> : undefined} />
    {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}
    <Card sx={{ mb: 2 }}><CardContent><Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.25}>
      <FormControl size="small" sx={{ minWidth: 240 }}><InputLabel>Bank</InputLabel><Select value={bankId} label="Bank" onChange={(event) => setBankId(event.target.value)} disabled={Boolean(session?.user.bankId)}><MenuItem value="">All banks</MenuItem>{(banks.data?.data ?? []).map((bank) => <MenuItem key={bank.id} value={bank.id}>{bank.name_en}</MenuItem>)}</Select></FormControl>
      <TextField size="small" sx={{ width: 170 }} label="Reporting year" type="number" value={year} onChange={(event) => setYear(event.target.value)} />
    </Stack></CardContent></Card>
    {coverage.data && year ? <Card sx={{ mb: 2 }}><CardContent><Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ alignItems: { md: 'center' } }}><div><Typography variant="h3">Document coverage · {year} E.C.</Typography><Typography color="text.secondary">{coverage.data.banks_with_documents} of {coverage.data.expected_banks} banks have a source document.</Typography></div><Chip sx={{ ml: { md: 'auto' } }} color={coverage.data.percentage === 100 ? 'success' : 'default'} label={`${Math.round(coverage.data.percentage)}% complete`} /></Stack>{coverage.data.missing_bank_names.length ? <Typography variant="body2" color="text.secondary" sx={{ mt: 1.5 }}>Missing: {coverage.data.missing_bank_names.slice(0, 8).join(', ')}{coverage.data.missing_bank_names.length > 8 ? ` +${coverage.data.missing_bank_names.length - 8} more` : ''}</Typography> : null}</CardContent></Card> : null}
    <Card><CardContent sx={{ p: 0 }}><Table><TableHead><TableRow><TableCell>Document</TableCell><TableCell>Bank</TableCell><TableCell>Year</TableCell><TableCell>Version</TableCell><TableCell>Size</TableCell><TableCell>Uploaded</TableCell><TableCell align="right">Action</TableCell></TableRow></TableHead><TableBody>{(documents.data ?? []).map((document) => <TableRow key={document.id}><TableCell><Typography sx={{ fontWeight: 700 }}>{document.title}</Typography><Typography variant="caption" color="text.secondary">{document.document_name}</Typography></TableCell><TableCell>{document.bank_id ? bankNames.get(document.bank_id) ?? 'Assigned bank' : 'General'}</TableCell><TableCell>{document.report_year ? `${document.report_year} E.C.` : '—'}</TableCell><TableCell>v{document.document_version}</TableCell><TableCell>{document.file_size_bytes ? `${formatNumber(document.file_size_bytes / 1_048_576)} MB` : '—'}</TableCell><TableCell>{new Date(document.created_at).toLocaleDateString()}</TableCell><TableCell align="right"><Button size="small" startIcon={<DownloadRounded />} onClick={() => download.mutate(document.id)}>Download</Button></TableCell></TableRow>)}{!documents.isLoading && !(documents.data ?? []).length ? <TableRow><TableCell colSpan={7} align="center" sx={{ py: 6 }}><Typography color="text.secondary">No documents match this selection.</Typography></TableCell></TableRow> : null}</TableBody></Table></CardContent></Card>
    <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} fullWidth maxWidth="sm"><DialogTitle>Upload source document</DialogTitle><DialogContent><Stack spacing={2} sx={{ mt: 1 }}><FormControl><InputLabel>Bank</InputLabel><Select value={uploadBankId} label="Bank" onChange={(event) => setUploadBankId(event.target.value)} disabled={Boolean(session?.user.bankId)}>{(banks.data?.data ?? []).map((bank) => <MenuItem key={bank.id} value={bank.id}>{bank.name_en}</MenuItem>)}</Select></FormControl><Stack direction="row" spacing={1.5}><TextField fullWidth label="Reporting year" type="number" value={uploadYear} onChange={(event) => setUploadYear(event.target.value)} /><TextField fullWidth value="Ethiopian" label="Calendar" disabled /></Stack><TextField label="Document title" value={title} onChange={(event) => setTitle(event.target.value)} /><Button component="label" variant="outlined" startIcon={<UploadFileRounded />}>{file?.name ?? 'Choose PDF, DOCX, XLSX or CSV'}<input hidden type="file" accept=".pdf,.docx,.xlsx,.csv" onChange={(event) => setFile(event.target.files?.[0] ?? null)} /></Button><TextField label="Notes" multiline minRows={2} value={notes} onChange={(event) => setNotes(event.target.value)} /></Stack></DialogContent><DialogActions><Button onClick={() => setDialogOpen(false)}>Cancel</Button><Button variant="contained" disabled={!uploadBankId || !uploadYear || title.trim().length < 2 || !file || upload.isPending} onClick={() => upload.mutate()}>Upload</Button></DialogActions></Dialog>
  </>;
}
