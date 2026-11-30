import { apiRequest } from '../../../shared/api/apiClient';
import {
  clearStoredSession,
  readStoredSession,
  writeStoredSession,
} from '../../../shared/api/sessionStore';
import {
  USER_ROLES,
  type AppUser,
  type AuthService,
  type AuthSession,
  type SignInCredentials,
  type UserRole,
  type UserStatus,
} from '../model/auth.types';

interface ApiUser {
  id: string;
  email: string;
  full_name: string;
  status: UserStatus;
  last_login_at: string | null;
  role_codes: string[];
  permissions: AppUser['permissions'];
  bank_id: string | null;
}

interface ApiTokenPair {
  access_token: string;
  refresh_token: string;
  expires_in: number;
  user: ApiUser;
}

const rolePriority: UserRole[] = [
  'ADMIN',
  'REVIEWER',
  'DATA_ENTRY_OFFICER',
  'ANALYST',
  'VIEWER',
];

function isUserRole(value: string): value is UserRole {
  return (USER_ROLES as readonly string[]).includes(value);
}

function fallbackPermissions(roles: UserRole[]): AppUser['permissions'] {
  if (roles.includes('ADMIN')) return ['portal:view', 'statistics:write', 'statistics:review', 'reports:export', 'imports:manage', 'cycles:manage', 'users:manage'];
  const values: AppUser['permissions'] = ['portal:view'];
  if (roles.includes('DATA_ENTRY_OFFICER')) values.push('statistics:write', 'imports:manage');
  if (roles.includes('REVIEWER')) values.push('statistics:review', 'reports:export');
  if (roles.includes('ANALYST')) values.push('reports:export');
  return [...new Set(values)];
}

export function mapApiUser(user: ApiUser): AppUser {
  const roles = user.role_codes.filter(isUserRole);
  const role = rolePriority.find((candidate) => roles.includes(candidate)) ?? 'VIEWER';
  const initials = user.full_name
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('');
  return {
    id: user.id,
    fullName: user.full_name,
    email: user.email,
    role,
    roles,
    status: user.status,
    lastActiveAt: user.last_login_at,
    initials,
    permissions: user.permissions ?? fallbackPermissions(roles),
    bankId: user.bank_id,
  };
}

function toSession(tokens: ApiTokenPair): AuthSession {
  return {
    user: mapApiUser(tokens.user),
    accessToken: tokens.access_token,
    refreshToken: tokens.refresh_token,
    expiresAt: new Date(Date.now() + tokens.expires_in * 1000).toISOString(),
  };
}

export const apiAuthService: AuthService = {
  getSession() {
    const session = readStoredSession<AppUser>();
    if (!session) return null;
    return {
      ...session,
      user: {
        ...session.user,
        permissions: session.user.permissions ?? fallbackPermissions(session.user.roles),
        bankId: session.user.bankId ?? null,
      },
    };
  },

  async signIn(credentials: SignInCredentials) {
    const tokens = await apiRequest<ApiTokenPair>('/auth/login', {
      method: 'POST',
      body: credentials,
      authenticated: false,
    });
    const session = toSession(tokens);
    writeStoredSession(session);
    return session;
  },

  async signOut() {
    const session = readStoredSession<AppUser>();
    try {
      if (session) {
        await apiRequest('/auth/logout', {
          method: 'POST',
          body: { refresh_token: session.refreshToken },
          accessToken: session.accessToken,
        });
      }
    } finally {
      clearStoredSession();
    }
  },
};
