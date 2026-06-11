import { effectivePermissions } from './permissions';
import type { DashboardUser } from './types';

/** Reglas ordenadas de más específica a más general (prefijo). */
export const ROUTE_ACCESS_RULES: { prefix: string; permissions: string[] }[] = [
  { prefix: '/dashboard/configuracion/usuarios-dashboard', permissions: ['dashboard_users:manage'] },
  { prefix: '/dashboard/configuracion/usuarios-red', permissions: ['network_users:manage'] },
  { prefix: '/dashboard/analytics', permissions: ['analytics:view'] },
  { prefix: '/dashboard/soc', permissions: ['soc:view'] },
  { prefix: '/dashboard/cisco', permissions: ['cisco:view', 'dashboard:view'] },
  { prefix: '/dashboard/datacenter', permissions: ['datacenter:view', 'dashboard:view'] },
  { prefix: '/dashboard', permissions: ['dashboard:view'] },
];

export type NavItemDef = {
  id: string;
  href: string;
  label: string;
  permissions: string[];
};

/** Orden fijo del menú lateral (Sprint 2). */
export const NAV_MENU_ITEMS: NavItemDef[] = [
  { id: 'datacenter', href: '/dashboard/datacenter', label: 'Data Center', permissions: ['datacenter:view', 'dashboard:view'] },
  { id: 'analytics', href: '/dashboard/analytics', label: 'Analytics de red', permissions: ['analytics:view'] },
  { id: 'soc', href: '/dashboard/soc/compliance', label: 'SOC', permissions: ['soc:view'] },
  { id: 'fortigate', href: '/dashboard', label: 'FortiGate', permissions: ['dashboard:view'] },
  { id: 'cisco', href: '/dashboard/cisco', label: 'Cisco', permissions: ['cisco:view', 'dashboard:view'] },
];

export const NAV_CONFIG_ITEMS: NavItemDef[] = [
  {
    id: 'dash-users',
    href: '/dashboard/configuracion/usuarios-dashboard',
    label: 'Usuarios Dashboard',
    permissions: ['dashboard_users:manage'],
  },
  {
    id: 'net-users',
    href: '/dashboard/configuracion/usuarios-red',
    label: 'Usuarios de red',
    permissions: ['network_users:manage'],
  },
];

export function permissionsListForUser(
  user: Pick<DashboardUser, 'role' | 'permissions' | 'useCustomPermissions'>,
): string[] {
  return effectivePermissions(user);
}

export function findRouteRule(pathname: string): { prefix: string; permissions: string[] } | null {
  const path = pathname.split('?')[0];
  for (const rule of ROUTE_ACCESS_RULES) {
    if (path === rule.prefix || path.startsWith(`${rule.prefix}/`)) {
      return rule;
    }
  }
  return null;
}

export function canAccessPathWithPermissions(permList: string[], pathname: string): boolean {
  const rule = findRouteRule(pathname);
  if (!rule) {
    return permList.includes('dashboard:view');
  }
  return rule.permissions.some((p) => permList.includes(p));
}

export function canAccessPath(
  user: Pick<DashboardUser, 'role' | 'permissions' | 'useCustomPermissions'>,
  pathname: string,
): boolean {
  return canAccessPathWithPermissions(permissionsListForUser(user), pathname);
}

export function visibleNavItems(
  user: Pick<DashboardUser, 'role' | 'permissions' | 'useCustomPermissions'>,
  items: NavItemDef[],
): NavItemDef[] {
  const perms = permissionsListForUser(user);
  return items.filter((item) => item.permissions.some((p) => perms.includes(p)));
}

export function homeRouteForUser(
  user: Pick<DashboardUser, 'role' | 'permissions' | 'useCustomPermissions'>,
): string {
  const perms = permissionsListForUser(user);
  if (perms.includes('datacenter:view')) return '/dashboard/datacenter';
  if (perms.includes('analytics:view')) return '/dashboard/analytics';
  if (perms.includes('soc:view')) return '/dashboard/soc/compliance';
  if (perms.includes('dashboard:view')) return '/dashboard';
  if (perms.includes('cisco:view')) return '/dashboard/cisco';
  return '/login';
}

/** Primera ruta del menú que el usuario puede abrir (fallback RouteGuard). */
export function fallbackRouteForUser(
  user: Pick<DashboardUser, 'role' | 'permissions' | 'useCustomPermissions'>,
): string {
  return homeRouteForUser(user);
}
