import { effectivePermissions } from './permissions';
import type { DashboardRole, DashboardUser } from './types';

export function homeRouteForRole(role: DashboardRole): string {
  return role === 'usuario' ? '/dashboard' : '/dashboard/analytics';
}

export function homeRouteForUser(user: Pick<DashboardUser, 'role' | 'permissions' | 'useCustomPermissions'>): string {
  const perms = effectivePermissions(user);
  return perms.includes('analytics:view') ? '/dashboard/analytics' : '/dashboard';
}
