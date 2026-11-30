import { createContext } from 'react';

import type { AuthSession, SignInCredentials } from '../model/auth.types';

export interface AuthContextValue {
  session: AuthSession | null;
  isAuthenticated: boolean;
  signIn(credentials: SignInCredentials): Promise<void>;
  signOut(): Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

