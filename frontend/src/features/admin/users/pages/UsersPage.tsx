import {
  AddRounded,
  BlockRounded,
  CheckCircleRounded,
  KeyRounded,
} from '@mui/icons-material';
import {
  Alert,
  Avatar,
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
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { ROLE_LABELS, USER_ROLES, type UserRole } from '../../../auth/model/auth.types';
import { banklyticsApi } from '../../../../shared/api/banklyticsApi';
import { PageHeader } from '../../../../shared/components/PageHeader';

function initials(name: string) {
  return name
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('');
}

export function UsersPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [role, setRole] = useState('');
  const [status, setStatus] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [newRole, setNewRole] = useState<UserRole>('VIEWER');
  const [newBankId, setNewBankId] = useState('');
  const [oneTimePassword, setOneTimePassword] = useState<string | null>(null);

  const usersQuery = useQuery({
    queryKey: ['users', search, role, status],
    queryFn: () => banklyticsApi.users.list({ search, role, status }),
  });
  const banksQuery = useQuery({ queryKey: ['banks', 'user-admin'], queryFn: () => banklyticsApi.banks.list() });
  const refresh = () => queryClient.invalidateQueries({ queryKey: ['users'] });
  const createUser = useMutation({
    mutationFn: () =>
      banklyticsApi.users.create({
        full_name: fullName,
        email,
        role_codes: [newRole],
        status: 'ACTIVE',
        bank_id: newBankId || null,
      }),
    onSuccess: (result) => {
      setOneTimePassword(result.one_time_password);
      setFullName('');
      setEmail('');
      setNewBankId('');
      void refresh();
    },
  });
  const updateUser = useMutation({
    mutationFn: ({ userId, payload }: { userId: string; payload: Record<string, unknown> }) =>
      banklyticsApi.users.update(userId, payload),
    onSuccess: () => void refresh(),
  });
  const resetPassword = useMutation({
    mutationFn: banklyticsApi.users.resetPassword,
    onSuccess: (result) => setOneTimePassword(result.one_time_password),
  });
  const users = usersQuery.data?.data ?? [];
  const error = usersQuery.error ?? createUser.error ?? updateUser.error ?? resetPassword.error;

  return (
    <>
      <PageHeader
        eyebrow="Administration"
        title="User management"
        description="Create staff accounts, assign operational roles and control account status."
        actions={
          <Button variant="contained" startIcon={<AddRounded />} onClick={() => setDialogOpen(true)}>
            Add user
          </Button>
        }
      />
      {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}
      {oneTimePassword ? (
        <Alert severity="warning" onClose={() => setOneTimePassword(null)} sx={{ mb: 2 }}>
          One-time password: <strong>{oneTimePassword}</strong>. Share it securely; it will not be shown again.
        </Alert>
      ) : null}
      <Card>
        <CardContent sx={{ p: 0 }}>
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={1.5} sx={{ p: 2.5 }}>
            <TextField
              label="Search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              sx={{ minWidth: 280 }}
            />
            <FormControl sx={{ minWidth: 200 }}>
              <InputLabel>Role</InputLabel>
              <Select value={role} label="Role" onChange={(event) => setRole(event.target.value)}>
                <MenuItem value="">All roles</MenuItem>
                {USER_ROLES.map((code) => <MenuItem key={code} value={code}>{ROLE_LABELS[code]}</MenuItem>)}
              </Select>
            </FormControl>
            <FormControl sx={{ minWidth: 160 }}>
              <InputLabel>Status</InputLabel>
              <Select value={status} label="Status" onChange={(event) => setStatus(event.target.value)}>
                <MenuItem value="">All statuses</MenuItem>
                <MenuItem value="ACTIVE">Active</MenuItem>
                <MenuItem value="INVITED">Invited</MenuItem>
                <MenuItem value="SUSPENDED">Suspended</MenuItem>
              </Select>
            </FormControl>
            <Typography color="text.secondary" sx={{ alignSelf: 'center', ml: { md: 'auto' } }}>
              {usersQuery.isLoading ? 'Loading…' : `${users.length} users`}
            </Typography>
          </Stack>
          <TableContainer>
            <Table sx={{ minWidth: 900 }}>
              <TableHead><TableRow><TableCell>User</TableCell><TableCell>Role</TableCell><TableCell>Bank scope</TableCell><TableCell>Status</TableCell><TableCell>Last login</TableCell><TableCell align="right">Actions</TableCell></TableRow></TableHead>
              <TableBody>
                {users.map((user) => (
                  <TableRow key={user.id} hover>
                    <TableCell>
                      <Stack direction="row" spacing={1.5} sx={{ alignItems: "center" }}>
                        <Avatar sx={{ bgcolor: 'primary.main', width: 38, height: 38 }}>{initials(user.full_name)}</Avatar>
                        <span><Typography variant="body2" sx={{ fontWeight: 700 }}>{user.full_name}</Typography><Typography variant="caption" color="text.secondary">{user.email}</Typography></span>
                      </Stack>
                    </TableCell>
                    <TableCell><Select size="small" value={user.bank_id ?? ''} onChange={(event) => updateUser.mutate({ userId: user.id, payload: { bank_id: event.target.value || null } })} sx={{ minWidth: 170 }}><MenuItem value="">All banks</MenuItem>{(banksQuery.data?.data ?? []).map((bank) => <MenuItem key={bank.id} value={bank.id}>{bank.short_name || bank.name_en}</MenuItem>)}</Select></TableCell>
                    <TableCell>
                      <Select
                        size="small"
                        value={user.role_codes[0] ?? 'VIEWER'}
                        onChange={(event) => updateUser.mutate({ userId: user.id, payload: { role_codes: [event.target.value] } })}
                        sx={{ minWidth: 190 }}
                      >
                        {USER_ROLES.map((code) => <MenuItem key={code} value={code}>{ROLE_LABELS[code]}</MenuItem>)}
                      </Select>
                    </TableCell>
                    <TableCell><Chip size="small" label={user.status} color={user.status === 'ACTIVE' ? 'success' : user.status === 'INVITED' ? 'warning' : 'default'} /></TableCell>
                    <TableCell>{user.last_login_at ? new Date(user.last_login_at).toLocaleString() : 'Never'}</TableCell>
                    <TableCell align="right">
                      <Stack direction="row" spacing={0.5} sx={{ justifyContent: "flex-end" }}>
                        <Button size="small" color="inherit" startIcon={<KeyRounded />} onClick={() => resetPassword.mutate(user.id)}>Reset</Button>
                        <Button
                          size="small"
                          color={user.status === 'ACTIVE' ? 'inherit' : 'success'}
                          startIcon={user.status === 'ACTIVE' ? <BlockRounded /> : <CheckCircleRounded />}
                          onClick={() => updateUser.mutate({ userId: user.id, payload: { status: user.status === 'ACTIVE' ? 'SUSPENDED' : 'ACTIVE' } })}
                        >
                          {user.status === 'ACTIVE' ? 'Suspend' : 'Activate'}
                        </Button>
                      </Stack>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </CardContent>
      </Card>
      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Add staff user</DialogTitle>
        <DialogContent><Stack spacing={2} sx={{ mt: 1 }}>
          <TextField label="Full name" value={fullName} onChange={(event) => setFullName(event.target.value)} />
          <TextField label="Email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} />
          <FormControl><InputLabel>Role</InputLabel><Select value={newRole} label="Role" onChange={(event) => setNewRole(event.target.value as UserRole)}>{USER_ROLES.map((code) => <MenuItem key={code} value={code}>{ROLE_LABELS[code]}</MenuItem>)}</Select></FormControl>
          <FormControl><InputLabel>Bank scope</InputLabel><Select value={newBankId} label="Bank scope" onChange={(event) => setNewBankId(event.target.value)}><MenuItem value="">All banks</MenuItem>{(banksQuery.data?.data ?? []).map((bank) => <MenuItem key={bank.id} value={bank.id}>{bank.name_en}</MenuItem>)}</Select></FormControl>
        </Stack></DialogContent>
        <DialogActions><Button onClick={() => setDialogOpen(false)}>Cancel</Button><Button variant="contained" disabled={!fullName.trim() || !email.trim() || createUser.isPending} onClick={() => createUser.mutate()}>Create user</Button></DialogActions>
      </Dialog>
    </>
  );
}
