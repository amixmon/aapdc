import type { UserRole } from '../../features/auth/model/auth.types';
import type { Permission } from '../../features/auth/model/auth.types';

export function hasRoleAccess(
  allowedRoles: readonly UserRole[] | undefined,
  currentRoles: readonly UserRole[],
) {
  return (
    allowedRoles === undefined ||
    currentRoles.some((role) => allowedRoles.includes(role))
  );
}

export function hasPermissionAccess(
  permission: Permission | undefined,
  currentPermissions: readonly Permission[],
) {
  return permission === undefined || currentPermissions.includes(permission);
}
