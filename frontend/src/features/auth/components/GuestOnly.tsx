import { Navigate } from 'react-router-dom';
import type { PropsWithChildren } from 'react';

import { useAuth } from '../context/useAuth';

export function GuestOnly({ children }: PropsWithChildren) {
  const { isAuthenticated } = useAuth();

  return isAuthenticated ? <Navigate to="/dashboard" replace /> : children;
}
