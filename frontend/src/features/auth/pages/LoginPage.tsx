import {
  ArrowForwardRounded,
  CheckCircleRounded,
  LockOutlined,
  MailOutlineRounded,
} from '@mui/icons-material';
import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  InputAdornment,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { zodResolver } from '@hookform/resolvers/zod';
import { useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { useLocation, useNavigate } from 'react-router-dom';
import { z } from 'zod';

import { OrganizationLogo } from '../../../shared/components/OrganizationLogo';
import { useAuth } from '../context/useAuth';

const signInSchema = z.object({
  email: z.string().trim().email('Enter a valid email address.'),
  password: z.string().min(1, 'Password is required.'),
});

type SignInForm = z.infer<typeof signInSchema>;

export function LoginPage() {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [submitError, setSubmitError] = useState<string | null>(null);
  const {
    control,
    handleSubmit,
    formState: { isSubmitting },
  } = useForm<SignInForm>({
    resolver: zodResolver(signInSchema),
    defaultValues: {
      email: '',
      password: '',
    },
  });

  const destination =
    (location.state as { from?: string } | null)?.from ?? '/dashboard';

  const onSubmit = handleSubmit(async (values) => {
    setSubmitError(null);
    try {
      await signIn(values);
      navigate(destination, { replace: true });
    } catch (error) {
      setSubmitError(error instanceof Error ? error.message : 'Unable to sign in.');
    }
  });

  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'grid',
        gridTemplateColumns: { xs: '1fr', lg: 'minmax(420px, 0.9fr) 1.1fr' },
        bgcolor: 'background.default',
      }}
    >
      <Stack
        component="main"
        sx={{ justifyContent: 'center', px: { xs: 2.5, sm: 6, xl: 12 }, py: 5 }}
      >
        <Stack sx={{ flexDirection: 'row', alignItems: 'center', gap: 1.2, mb: 5 }}>
          <OrganizationLogo size={56} />
          <Box>
            <Typography variant="h3" sx={{ maxWidth: 390 }}>
              Addis Ababa City Administration Plan and Development Bureau
            </Typography>
            <Typography variant="caption" color="text.secondary">
              Banking statistics and analytics portal
            </Typography>
          </Box>
        </Stack>

        <Box sx={{ maxWidth: 480, width: '100%' }}>
          <Typography variant="overline" color="primary.main">
            Secure office access
          </Typography>
          <Typography variant="h1" sx={{ fontSize: { xs: '2rem', sm: '2.5rem' } }}>
            Welcome back
          </Typography>
          <Typography color="text.secondary" sx={{ mt: 1, mb: 3.5 }}>
            Sign in to manage banking statistics, reviews and analytics.
          </Typography>

          {submitError ? <Alert severity="error" sx={{ mb: 2 }}>{submitError}</Alert> : null}

          <Box component="form" onSubmit={onSubmit} noValidate>
            <Stack spacing={2}>
              <Controller
                name="email"
                control={control}
                render={({ field, fieldState }) => (
                  <TextField
                    {...field}
                    label="Email address"
                    autoComplete="username"
                    error={Boolean(fieldState.error)}
                    helperText={fieldState.error?.message}
                    fullWidth
                    slotProps={{
                      input: {
                        startAdornment: (
                          <InputAdornment position="start">
                            <MailOutlineRounded fontSize="small" />
                          </InputAdornment>
                        ),
                      },
                    }}
                  />
                )}
              />
              <Controller
                name="password"
                control={control}
                render={({ field, fieldState }) => (
                  <TextField
                    {...field}
                    label="Password"
                    type="password"
                    autoComplete="current-password"
                    error={Boolean(fieldState.error)}
                    helperText={fieldState.error?.message}
                    fullWidth
                    slotProps={{
                      input: {
                        startAdornment: (
                          <InputAdornment position="start">
                            <LockOutlined fontSize="small" />
                          </InputAdornment>
                        ),
                      },
                    }}
                  />
                )}
              />
              <Button
                type="submit"
                variant="contained"
                size="large"
                disabled={isSubmitting}
                endIcon={isSubmitting ? <CircularProgress size={18} color="inherit" /> : <ArrowForwardRounded />}
              >
                Sign in
              </Button>
            </Stack>
          </Box>

          <Typography variant="caption" color="text.secondary" sx={{ mt: 1.5, display: 'block' }}>
            Use an active staff account created by an administrator. The initial administrator is configured by the backend environment.
          </Typography>
        </Box>
      </Stack>

      <Box
        component="aside"
        sx={{
          display: { xs: 'none', lg: 'flex' },
          alignItems: 'center',
          justifyContent: 'center',
          color: 'primary.contrastText',
          bgcolor: 'primary.main',
        }}
      >
        <Box sx={{ maxWidth: 520, px: 6 }}>
          <Box sx={{ display: 'flex', justifyContent: 'center', mb: 3 }}>
            <OrganizationLogo size={240} />
          </Box>
          <Chip label="Offline-first" color="secondary" sx={{ mb: 3, fontWeight: 750 }} />
          <Typography variant="h1" sx={{ fontSize: '2.35rem', maxWidth: 430 }}>
            AAPDC banking intelligence portal
          </Typography>
          <Typography sx={{ mt: 1.5, mb: 3.5, lineHeight: 1.7, opacity: 0.8 }}>
            One traceable workspace for Ethiopian banking statistics, validation and analysis.
          </Typography>
          <Stack spacing={2}>
            {[
              'Role-based operational workflows',
              'Reviewed and auditable statistics',
              'Designed for office LAN deployment',
            ].map((item) => (
              <Stack key={item} sx={{ flexDirection: 'row', gap: 1.2, alignItems: 'center' }}>
                <CheckCircleRounded color="secondary" fontSize="small" />
                <Typography>{item}</Typography>
              </Stack>
            ))}
          </Stack>
        </Box>
      </Box>
    </Box>
  );
}
