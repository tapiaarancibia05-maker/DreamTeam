export { homeRouteForUser, fallbackRouteForUser } from './route-permissions';

import type { DashboardRole } from './types';

/** Landing por rol (sin permisos personalizados). */
export function homeRouteForRole(role: DashboardRole): string {
  if (role === 'usuario') return '/dashboard';
  return '/dashboard/analytics';
}
