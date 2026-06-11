import type { DashboardRole, DashboardUser } from './types';

export const PERMISSION_CATALOG: { id: string; label: string }[] = [
  { id: 'datacenter:view', label: 'Ver topología Data Center' },
  { id: 'dashboard:view', label: 'Ver panel FortiGate (interfaces y clientes)' },
  { id: 'dashboard:action', label: 'Modificar interfaces FortiGate' },
  { id: 'cisco:view', label: 'Ver panel Cisco (switch lan5)' },
  { id: 'cisco:action', label: 'Administrar puertos Cisco' },
  { id: 'analytics:view', label: 'Ver Analytics de red' },
  { id: 'soc:view', label: 'Ver cumplimiento SOC y listas de bloqueo' },
  { id: 'soc:action', label: 'Bloquear y desbloquear IP/URL en FortiGate' },
  { id: 'network_users:manage', label: 'Gestionar usuarios de red (portal cautivo)' },
  { id: 'dashboard_users:manage', label: 'Gestionar usuarios del dashboard y permisos' },
  { id: 'fortigate:config', label: 'Ver configuración activa del FortiGate' },
  { id: 'fortigate:admin_actions', label: 'Gestión avanzada del dispositivo' },
];

const ROLE_PERMISSIONS: Record<DashboardRole, string[]> = {
  administrador: PERMISSION_CATALOG.map((p) => p.id),
  supervisor: [
    'datacenter:view',
    'dashboard:view',
    'dashboard:action',
    'cisco:view',
    'cisco:action',
    'analytics:view',
    'soc:view',
    'soc:action',
    'network_users:manage',
  ],
  usuario: ['dashboard:view', 'datacenter:view', 'cisco:view'],
};

export function permissionsForRole(role: DashboardRole): string[] {
  return [...(ROLE_PERMISSIONS[role] ?? [])];
}

const SOC_ADMIN = ['soc:view', 'soc:action'] as const;

export function effectivePermissions(user: Pick<DashboardUser, 'role' | 'permissions'>): string[] {
  let perms: string[];
  if (user.permissions?.length) {
    perms = [...user.permissions];
  } else {
    perms = permissionsForRole(user.role);
  }
  if (user.role === 'administrador') {
    for (const p of SOC_ADMIN) {
      if (!perms.includes(p)) perms.push(p);
    }
  }
  return perms;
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
