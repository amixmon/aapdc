import { Navigate, Outlet } from 'react-router-dom';

import type { Permission } from '../model/auth.types';
import { useAuth } from '../context/useAuth';

export function RequirePermission({ permission }: { permission: Permission }) {
  const { session } = useAuth();
  return session?.user.permissions.includes(permission) ? <Outlet /> : <Navigate to="/unauthorized" replace />;
}
