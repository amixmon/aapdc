export const USER_ROLES = [
  'ADMIN',
  'DATA_ENTRY_OFFICER',
  'REVIEWER',
  'ANALYST',
  'VIEWER',
] as const;

export type UserRole = (typeof USER_ROLES)[number];

export const ROLE_LABELS: Record<UserRole, string> = {
  ADMIN: 'Administrator',
  DATA_ENTRY_OFFICER: 'Data Entry Officer',
  REVIEWER: 'Reviewer / Statistician',
  ANALYST: 'Analyst',
  VIEWER: 'Viewer',
};

export type UserStatus = 'ACTIVE' | 'INVITED' | 'SUSPENDED';
export type Permission =
  | 'portal:view'
  | 'statistics:write'
  | 'statistics:review'
  | 'reports:export'
  | 'imports:manage'
  | 'cycles:manage'
  | 'users:manage';

export interface AppUser {
  id: string;
  fullName: string;
  email: string;
  role: UserRole;
  roles: UserRole[];
  status: UserStatus;
  lastActiveAt: string | null;
  initials: string;
  permissions: Permission[];
  bankId: string | null;
}

export interface AuthSession {
  user: AppUser;
  accessToken: string;
  refreshToken: string;
  expiresAt: string;
}

export interface SignInCredentials {
  email: string;
  password: string;
}

export interface AuthService {
  getSession(): AuthSession | null;
  signIn(credentials: SignInCredentials): Promise<AuthSession>;
  signOut(): Promise<void>;
}
