import {
  AddRounded,
  ApartmentRounded,
  DomainAddRounded,
  OpenInNewRounded,
  UploadRounded,
} from '@mui/icons-material';
import {
  Alert,
  Avatar,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { useAuth } from '../../auth/context/useAuth';
import { banklyticsApi } from '../../../shared/api/banklyticsApi';
import { PageHeader } from '../../../shared/components/PageHeader';

export function BanksPage() {
  const { session } = useAuth();
  const queryClient = useQueryClient();
  const canManageBanks = session?.user.roles.includes('ADMIN') ?? false;
  const canEnterData = session?.user.roles.some((role) => ['ADMIN', 'DATA_ENTRY_OFFICER'].includes(role)) ?? false;
  const [search, setSearch] = useState('');
  const [selectedBankId, setSelectedBankId] = useState<string | null>(null);
  const [bankDialog, setBankDialog] = useState(false);
  const [branchDialog, setBranchDialog] = useState(false);
  const [infrastructureDialog, setInfrastructureDialog] = useState(false);
  const [bankCode, setBankCode] = useState('');
  const [bankName, setBankName] = useState('');
  const [bankShortName, setBankShortName] = useState('');
  const [year, setYear] = useState('2017');
  const [calendar, setCalendar] = useState('ETHIOPIAN');
  const [addisBranches, setAddisBranches] = useState('0');
  const [regionalBranches, setRegionalBranches] = useState('0');
  const [totalBranches, setTotalBranches] = useState('');
  const [ownership, setOwnership] = useState('OWNED');
  const [buildingName, setBuildingName] = useState('');
  const [address, setAddress] = useState('');
  const [logoError, setLogoError] = useState<string | null>(null);

  const banksQuery = useQuery({
    queryKey: ['banks', search],
    queryFn: () => banklyticsApi.banks.list(search),
  });
  const selectedBank = banksQuery.data?.data.find((bank) => bank.id === selectedBankId) ?? null;
  const branchesQuery = useQuery({
    queryKey: ['branches', selectedBankId],
    queryFn: () => banklyticsApi.banks.branches(selectedBankId!),
    enabled: Boolean(selectedBankId),
  });
  const infrastructureQuery = useQuery({
    queryKey: ['infrastructure', selectedBankId],
    queryFn: () => banklyticsApi.banks.infrastructure(selectedBankId!),
    enabled: Boolean(selectedBankId),
  });
  const statisticsQuery = useQuery({
    queryKey: ['statistics', 'bank', selectedBankId],
    queryFn: () => banklyticsApi.statistics.list({ bank_id: selectedBankId!, current_verified_only: true }),
    enabled: Boolean(selectedBankId),
  });
  const createBank = useMutation({
    mutationFn: () => banklyticsApi.banks.create({ code: bankCode, name_en: bankName, short_name: bankShortName || null }),
    onSuccess: (bank) => {
      setSelectedBankId(bank.id);
      setBankDialog(false);
      setBankCode(''); setBankName(''); setBankShortName('');
      void queryClient.invalidateQueries({ queryKey: ['banks'] });
    },
  });
  const createBranch = useMutation({
    mutationFn: () => banklyticsApi.banks.createBranch(selectedBankId!, {
      year: Number(year), calendar_system: calendar,
      addis_ababa_branches: Number(addisBranches), regional_branches: Number(regionalBranches),
      nationwide_total_branches: Number(totalBranches),
    }),
    onSuccess: () => { setBranchDialog(false); void queryClient.invalidateQueries({ queryKey: ['branches', selectedBankId] }); },
  });
  const createInfrastructure = useMutation({
    mutationFn: () => banklyticsApi.banks.createInfrastructure(selectedBankId!, {
      headquarters_ownership: ownership, building_name: buildingName || null, address: address || null,
    }),
    onSuccess: () => { setInfrastructureDialog(false); void queryClient.invalidateQueries({ queryKey: ['infrastructure', selectedBankId] }); },
  });
  const toggleBank = useMutation({
    mutationFn: (active: boolean) => banklyticsApi.banks.update(selectedBankId!, { is_active: active }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['banks'] }),
  });
  const uploadLogo = useMutation({
    mutationFn: (file: File) => banklyticsApi.banks.uploadLogo(selectedBankId!, file),
    onMutate: () => setLogoError(null),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['banks'] }),
  });
  const error = banksQuery.error ?? branchesQuery.error ?? infrastructureQuery.error ?? statisticsQuery.error ?? createBank.error ?? createBranch.error ?? createInfrastructure.error ?? toggleBank.error ?? uploadLogo.error;

  const selectLogo = (file: File | undefined) => {
    if (!file) return;
    if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) {
      setLogoError('Choose a PNG, JPEG, or WebP image.');
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setLogoError('The source image must be 5 MB or smaller.');
      return;
    }
    uploadLogo.mutate(file);
  };

  return (
    <>
      <PageHeader eyebrow="Bank directory" title="Banks" description="Bank profiles, verified statistics, historical branches and infrastructure." actions={canManageBanks ? <Button variant="contained" startIcon={<AddRounded />} onClick={() => setBankDialog(true)}>Add bank</Button> : undefined} />
      {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}
      {logoError ? <Alert severity="error" onClose={() => setLogoError(null)} sx={{ mb: 2 }}>{logoError}</Alert> : null}
      <Grid container spacing={2.5}>
        <Grid size={{ xs: 12, lg: 5 }}>
          <Card><CardContent sx={{ p: 0 }}>
            <Box sx={{ p: 2.5 }}><TextField fullWidth label="Search banks" value={search} onChange={(event) => setSearch(event.target.value)} /></Box>
            <TableContainer><Table><TableHead><TableRow><TableCell>Bank</TableCell><TableCell>Type</TableCell><TableCell>Status</TableCell></TableRow></TableHead><TableBody>
              {(banksQuery.data?.data ?? []).map((bank) => (
                <TableRow
                  key={bank.id}
                  hover
                  selected={bank.id === selectedBankId}
                  onClick={() => setSelectedBankId(bank.id)}
                  sx={{ cursor: 'pointer' }}
                >
                  <TableCell>
                    <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
                      <Avatar
                        src={bank.logo_url ?? undefined}
                        alt={`${bank.name_en} logo`}
                        variant="rounded"
                        sx={{ width: 40, height: 40, bgcolor: 'primary.main' }}
                      >
                        {bank.code.slice(0, 2)}
                      </Avatar>
                      <Box>
                        <Typography sx={{ fontWeight: 700 }}>{bank.name_en}</Typography>
                        <Typography variant="caption" color="text.secondary">{bank.code}</Typography>
                      </Box>
                    </Stack>
                  </TableCell>
                  <TableCell>{bank.bank_type.replaceAll('_', ' ')}</TableCell>
                  <TableCell><Chip size="small" color={bank.is_active ? 'success' : 'default'} label={bank.is_active ? 'Active' : 'Inactive'} /></TableCell>
                </TableRow>
              ))}
            </TableBody></Table></TableContainer>
          </CardContent></Card>
        </Grid>
        <Grid size={{ xs: 12, lg: 7 }}>
          {selectedBank ? <Stack spacing={2.5}>
            <Card>
              <CardContent>
                <Stack
                  direction={{ xs: 'column', sm: 'row' }}
                  spacing={2}
                  sx={{ justifyContent: 'space-between', alignItems: { sm: 'flex-start' } }}
                >
                  <Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}>
                    <Avatar
                      src={selectedBank.logo_url ?? undefined}
                      alt={`${selectedBank.name_en} logo`}
                      variant="rounded"
                      sx={{ width: 72, height: 72, bgcolor: 'primary.main', fontSize: '1.25rem' }}
                    >
                      {selectedBank.code.slice(0, 2)}
                    </Avatar>
                    <Box>
                      <Typography variant="overline" color="primary.main">{selectedBank.code}</Typography>
                      <Typography variant="h2">{selectedBank.name_en}</Typography>
                      <Typography color="text.secondary">{selectedBank.profile?.headquarters_address ?? 'Headquarters not recorded'} · {selectedBank.ownership_type}</Typography>
                      {selectedBank.logo_size_bytes ? (
                        <Typography variant="caption" color="text.secondary">
                          WebP · {selectedBank.logo_width}×{selectedBank.logo_height} · {Math.ceil(selectedBank.logo_size_bytes / 1024)} KB
                        </Typography>
                      ) : null}
                    </Box>
                  </Stack>
                  <Stack spacing={0.75} sx={{ alignItems: { sm: 'flex-end' } }}>
                    <Button component={Link} to={`/banks/${selectedBank.id}`} variant="contained" startIcon={<OpenInNewRounded />}>Open analytics</Button>
                    {canManageBanks ? (
                      <>
                      <Stack direction="row" spacing={1}>
                        <Button
                          component="label"
                          variant="outlined"
                          startIcon={<UploadRounded />}
                          disabled={uploadLogo.isPending}
                        >
                          {uploadLogo.isPending ? 'Processing…' : selectedBank.logo_url ? 'Replace logo' : 'Upload logo'}
                          <input
                            hidden
                            type="file"
                            accept="image/png,image/jpeg,image/webp"
                            onChange={(event) => {
                              selectLogo(event.target.files?.[0]);
                              event.target.value = '';
                            }}
                          />
                        </Button>
                        <Button color="inherit" onClick={() => toggleBank.mutate(!selectedBank.is_active)}>
                          {selectedBank.is_active ? 'Deactivate' : 'Activate'}
                        </Button>
                      </Stack>
                      <Typography variant="caption" color="text.secondary">
                        PNG, JPEG or WebP up to 5 MB. Stored as compressed WebP.
                      </Typography>
                      </>
                    ) : null}
                  </Stack>
                </Stack>
              </CardContent>
            </Card>
            <Grid container spacing={2}>
              <Grid size={{ xs: 12, md: 4 }}><Card><CardContent><Typography variant="overline">Verified metrics</Typography><Typography variant="h2">{statisticsQuery.data?.data.length ?? 0}</Typography></CardContent></Card></Grid>
              <Grid size={{ xs: 12, md: 4 }}><Card><CardContent><Typography variant="overline">Branch periods</Typography><Typography variant="h2">{branchesQuery.data?.length ?? 0}</Typography></CardContent></Card></Grid>
              <Grid size={{ xs: 12, md: 4 }}><Card><CardContent><Typography variant="overline">Infrastructure</Typography><Typography variant="h2">{infrastructureQuery.data?.length ?? 0}</Typography></CardContent></Card></Grid>
            </Grid>
            <Card><CardContent><Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "center", mb: 2 }}><Typography variant="h3">Branch history</Typography>{canEnterData ? <Button startIcon={<DomainAddRounded />} onClick={() => setBranchDialog(true)}>Add period</Button> : null}</Stack>{(branchesQuery.data ?? []).map((item) => <Stack key={item.id} direction="row" sx={{ justifyContent: "space-between", py: 1, borderBottom: 1, borderColor: 'divider' }}><span>{item.reporting_period.label}</span><strong>{item.nationwide_total_branches.toLocaleString()} branches</strong></Stack>)}{branchesQuery.data?.length === 0 ? <Typography color="text.secondary">No branch history recorded.</Typography> : null}</CardContent></Card>
            <Card><CardContent><Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "center", mb: 2 }}><Typography variant="h3">Infrastructure</Typography>{canEnterData ? <Button startIcon={<ApartmentRounded />} onClick={() => setInfrastructureDialog(true)}>Add record</Button> : null}</Stack>{(infrastructureQuery.data ?? []).map((item) => <Stack key={item.id} direction="row" sx={{ justifyContent: "space-between", py: 1, borderBottom: 1, borderColor: 'divider' }}><span>{item.building_name ?? 'Headquarters building'}</span><Chip size="small" label={item.headquarters_ownership.replaceAll('_', ' ')} /></Stack>)}{infrastructureQuery.data?.length === 0 ? <Typography color="text.secondary">No infrastructure records.</Typography> : null}</CardContent></Card>
          </Stack> : <Card><CardContent sx={{ py: 8, textAlign: 'center' }}><Typography variant="h3">Select a bank</Typography><Typography color="text.secondary">Choose a bank to view its connected records.</Typography></CardContent></Card>}
        </Grid>
      </Grid>
      <Dialog open={bankDialog} onClose={() => setBankDialog(false)} fullWidth maxWidth="sm"><DialogTitle>Add bank</DialogTitle><DialogContent><Stack spacing={2} sx={{ mt: 1 }}><TextField label="Bank code" value={bankCode} onChange={(e) => setBankCode(e.target.value.toUpperCase())} /><TextField label="Official English name" value={bankName} onChange={(e) => setBankName(e.target.value)} /><TextField label="Short name" value={bankShortName} onChange={(e) => setBankShortName(e.target.value)} /></Stack></DialogContent><DialogActions><Button onClick={() => setBankDialog(false)}>Cancel</Button><Button variant="contained" disabled={!bankCode || !bankName || createBank.isPending} onClick={() => createBank.mutate()}>Create</Button></DialogActions></Dialog>
      <Dialog open={branchDialog} onClose={() => setBranchDialog(false)} fullWidth maxWidth="sm"><DialogTitle>Add branch period</DialogTitle><DialogContent><Stack spacing={2} sx={{ mt: 1 }}><Stack direction="row" spacing={2}><TextField label="Year" type="number" value={year} onChange={(e) => setYear(e.target.value)} /><FormControl fullWidth><InputLabel>Calendar</InputLabel><Select value={calendar} label="Calendar" onChange={(e) => setCalendar(e.target.value)}><MenuItem value="ETHIOPIAN">Ethiopian</MenuItem><MenuItem value="GREGORIAN">Gregorian</MenuItem></Select></FormControl></Stack><TextField label="Addis Ababa branches" type="number" value={addisBranches} onChange={(e) => setAddisBranches(e.target.value)} /><TextField label="Regional branches" type="number" value={regionalBranches} onChange={(e) => setRegionalBranches(e.target.value)} /><TextField label="Nationwide total" type="number" value={totalBranches} onChange={(e) => setTotalBranches(e.target.value)} /></Stack></DialogContent><DialogActions><Button onClick={() => setBranchDialog(false)}>Cancel</Button><Button variant="contained" disabled={!totalBranches || createBranch.isPending} onClick={() => createBranch.mutate()}>Save</Button></DialogActions></Dialog>
      <Dialog open={infrastructureDialog} onClose={() => setInfrastructureDialog(false)} fullWidth maxWidth="sm"><DialogTitle>Add infrastructure</DialogTitle><DialogContent><Stack spacing={2} sx={{ mt: 1 }}><FormControl><InputLabel>Ownership</InputLabel><Select value={ownership} label="Ownership" onChange={(e) => setOwnership(e.target.value)}>{['OWNED','RENTED','PURCHASED','UNDER_CONSTRUCTION','OTHER'].map((value) => <MenuItem key={value} value={value}>{value.replaceAll('_',' ')}</MenuItem>)}</Select></FormControl><TextField label="Building name" value={buildingName} onChange={(e) => setBuildingName(e.target.value)} /><TextField label="Address" value={address} onChange={(e) => setAddress(e.target.value)} /></Stack></DialogContent><DialogActions><Button onClick={() => setInfrastructureDialog(false)}>Cancel</Button><Button variant="contained" disabled={createInfrastructure.isPending} onClick={() => createInfrastructure.mutate()}>Save</Button></DialogActions></Dialog>
    </>
  );
}
