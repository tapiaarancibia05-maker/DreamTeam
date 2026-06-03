import { effectivePermissions } from './permissions';
import type { DashboardRole, DashboardUser } from './types';

export function homeRouteForRole(role: DashboardRole): string {
  return role === 'usuario' ? '/dashboard' : '/dashboard/analytics';
}

export function homeRouteForUser(user: Pick<DashboardUser, 'role' | 'permissions' | 'useCustomPermissions'>): string {
  const perms = effectivePermissions(user);
  if (perms.includes('analytics:view')) return '/dashboard/analytics';
  if (perms.includes('soc:view')) return '/dashboard/soc/compliance';
  return '/dashboard';
}
