import {
  useCallback,
  useMemo,
  useEffect,
  useState,
  type PropsWithChildren,
} from 'react';

import type {
  AuthSession,
  SignInCredentials,
} from '../model/auth.types';
import { subscribeToSession } from '../../../shared/api/sessionStore';
import { apiAuthService } from '../services/apiAuthService';
import { AuthContext, type AuthContextValue } from './auth.context';

export function AuthProvider({ children }: PropsWithChildren) {
  const [session, setSession] = useState<AuthSession | null>(() =>
    apiAuthService.getSession(),
  );

  useEffect(
    () => subscribeToSession(() => setSession(apiAuthService.getSession())),
    [],
  );

  const signIn = useCallback(async (credentials: SignInCredentials) => {
    const nextSession = await apiAuthService.signIn(credentials);
    setSession(nextSession);
  }, []);

  const signOut = useCallback(async () => {
    await apiAuthService.signOut();
    setSession(null);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      session,
      isAuthenticated: session !== null,
      signIn,
      signOut,
    }),
    [session, signIn, signOut],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
