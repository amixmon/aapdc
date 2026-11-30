import { Navigate, Outlet } from 'react-router-dom';

import { useAuth } from '../context/useAuth';
import type { UserRole } from '../model/auth.types';

interface RequireRoleProps {
  allowedRoles: readonly UserRole[];
}

export function RequireRole({ allowedRoles }: RequireRoleProps) {
  const { session } = useAuth();

  if (
    !session ||
    !session.user.roles.some((role) => allowedRoles.includes(role))
  ) {
    return <Navigate to="/unauthorized" replace />;
  }

  return <Outlet />;
}
