import { AdminPanelSettingsRounded } from '@mui/icons-material';
import { Alert, Avatar, Card, CardContent, Chip, Grid, Stack, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';

import { banklyticsApi } from '../../../../shared/api/banklyticsApi';
import { PageHeader } from '../../../../shared/components/PageHeader';

export function RolesPage() {
  const rolesQuery = useQuery({ queryKey: ['roles'], queryFn: banklyticsApi.roles.list });
  const usersQuery = useQuery({ queryKey: ['users', 'role-counts'], queryFn: () => banklyticsApi.users.list() });
  const error = rolesQuery.error ?? usersQuery.error;

  return (
    <>
      <PageHeader eyebrow="Administration" title="Roles" description="Fixed operational roles returned by the authorization service." />
      <Alert severity="info" sx={{ mb: 2.5 }}>Role definitions are managed by the backend. Fine-grained permission policies can be attached later without changing these identifiers.</Alert>
      {error ? <Alert severity="error" sx={{ mb: 2 }}>{error.message}</Alert> : null}
      <Grid container spacing={2.25}>
        {(rolesQuery.data ?? []).map((role) => {
          const count = usersQuery.data?.data.filter((user) => user.role_codes.includes(role.code)).length ?? 0;
          return (
            <Grid key={role.id} size={{ xs: 12, md: 6, xl: 4 }}>
              <Card sx={{ height: '100%' }}><CardContent sx={{ p: 3 }}>
                <Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "flex-start", mb: 2 }}>
                  <Avatar sx={{ bgcolor: 'primary.main' }}><AdminPanelSettingsRounded /></Avatar>
                  <Chip size="small" label={`${count} member${count === 1 ? '' : 's'}`} variant="outlined" />
                </Stack>
                <Typography variant="h3">{role.name}</Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>{role.description}</Typography>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 2 }}>Code: {role.code}</Typography>
              </CardContent></Card>
            </Grid>
          );
        })}
      </Grid>
    </>
  );
}
