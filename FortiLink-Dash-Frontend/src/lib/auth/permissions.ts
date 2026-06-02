import type { DashboardRole, DashboardUser } from './types';

export const PERMISSION_CATALOG: { id: string; label: string }[] = [
  { id: 'dashboard:view', label: 'Ver panel FortiGate (interfaces y clientes)' },
  { id: 'dashboard:action', label: 'Modificar interfaces (columna Acción)' },
  { id: 'analytics:view', label: 'Ver Analytics de red' },
  { id: 'network_users:manage', label: 'Gestionar usuarios de red (portal cautivo)' },
  { id: 'dashboard_users:manage', label: 'Gestionar usuarios del dashboard y permisos' },
  { id: 'fortigate:config', label: 'Ver configuración activa del FortiGate' },
  { id: 'fortigate:admin_actions', label: 'Gestión avanzada del dispositivo' },
];

const ROLE_PERMISSIONS: Record<DashboardRole, string[]> = {
  administrador: PERMISSION_CATALOG.map((p) => p.id),
  supervisor: [
    'dashboard:view',
    'dashboard:action',
    'analytics:view',
    'network_users:manage',
  ],
  usuario: ['dashboard:view'],
};

export function permissionsForRole(role: DashboardRole): string[] {
  return [...(ROLE_PERMISSIONS[role] ?? [])];
}

export function effectivePermissions(user: Pick<DashboardUser, 'role' | 'permissions'>): string[] {
  if (user.permissions?.length) {
    return [...user.permissions];
  }
  return permissionsForRole(user.role);
}

export function can(
  user: Pick<DashboardUser, 'role' | 'permissions'> | null | undefined,
  permission: string,
): boolean {
  if (!user) return false;
  return effectivePermissions(user).includes(permission);
}

export const ROLE_LABELS: Record<DashboardRole, string> = {
  administrador: 'Administrador',
  supervisor: 'Supervisor',
  usuario: 'Usuario',
};
