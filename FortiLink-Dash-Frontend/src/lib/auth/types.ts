export type DashboardRole = 'administrador' | 'supervisor' | 'usuario';

export type DashboardUser = {
  id: number;
  username: string;
  fullName: string;
  email: string;
  role: DashboardRole;
  isActive: boolean;
  permissions?: string[];
  useCustomPermissions?: boolean;
};

export type AuthState = {
  user: DashboardUser | null;
  token: string | null;
  permissions: string[];
  loading: boolean;
};
