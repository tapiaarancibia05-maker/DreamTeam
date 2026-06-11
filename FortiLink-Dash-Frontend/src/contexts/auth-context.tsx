'use client';

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { useRouter } from 'next/navigation';
import { apiFetch } from '@/lib/auth/api';
import { canAccessPath, homeRouteForUser } from '@/lib/auth/route-permissions';
import { can, permissionsForRole } from '@/lib/auth/permissions';
import {
  clearAuth,
  getStoredToken,
  getStoredUser,
  persistAuth,
} from '@/lib/auth/storage';
import type { DashboardRole, DashboardUser } from '@/lib/auth/types';
import { armEmergencyAudio } from '@/lib/soc/emergency-sound';

type AuthContextValue = {
  user: DashboardUser | null;
  token: string | null;
  loading: boolean;
  login: (username: string, password: string, redirectTo?: string | null) => Promise<void>;
  logout: () => void;
  refreshMe: () => Promise<void>;
  hasPermission: (permission: string) => boolean;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const router = useRouter();
  const [user, setUser] = useState<DashboardUser | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshMe = useCallback(async () => {
    const t = getStoredToken();
    if (!t) {
      setUser(null);
      setToken(null);
      return;
    }
    const res = await apiFetch('/api/auth/me');
    if (!res.ok) {
      clearAuth();
      setUser(null);
      setToken(null);
      return;
    }
    const body = (await res.json()) as { user: DashboardUser };
    setUser(body.user);
    setToken(t);
    persistAuth(t, body.user);
  }, []);

  useEffect(() => {
    const boot = async () => {
      const t = getStoredToken();
      const u = getStoredUser();
      if (!t || !u) {
        setLoading(false);
        return;
      }
      setToken(t);
      setUser(u);
      try {
        await Promise.race([
          refreshMe(),
          new Promise<void>((_, reject) =>
            setTimeout(() => reject(new Error('timeout')), 20_000),
          ),
        ]);
      } catch {
        clearAuth();
        setUser(null);
        setToken(null);
      } finally {
        setLoading(false);
      }
    };
    void boot();
  }, [refreshMe]);

  const login = useCallback(
    async (username: string, password: string, redirectTo?: string | null) => {
      const res = await apiFetch('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      });
      const body = (await res.json().catch(() => ({}))) as {
        accessToken?: string;
        user?: DashboardUser;
        error?: string;
        detail?: string;
      };
      if (!res.ok || !body.accessToken || !body.user) {
        const msg =
          body.error ||
          (typeof body.detail === 'string' ? body.detail : '') ||
          (res.status === 503
            ? 'Servicio no disponible. Verifique backend AWS y RDS.'
            : res.status === 401
              ? 'Usuario o contraseña incorrectos.'
              : `Error HTTP ${res.status}`);
        throw new Error(msg);
      }
      persistAuth(body.accessToken, body.user);
      setToken(body.accessToken);
      setUser(body.user);
      await armEmergencyAudio();
      const home = homeRouteForUser(body.user);
      const target =
        redirectTo && canAccessPath(body.user, redirectTo) ? redirectTo : home;
      router.push(target);
    },
    [router],
  );

  const logout = useCallback(() => {
    clearAuth();
    setToken(null);
    setUser(null);
    router.push('/login');
  }, [router]);

  const hasPermission = useCallback(
    (permission: string) => can(user ?? undefined, permission),
    [user],
  );

  const value = useMemo(
    () => ({
      user,
      token,
      loading,
      login,
      logout,
      refreshMe,
      hasPermission,
    }),
    [user, token, loading, login, logout, refreshMe, hasPermission],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth debe usarse dentro de AuthProvider');
  }
  return ctx;
}

export function useRole(): DashboardRole | undefined {
  return useAuth().user?.role;
}

export { permissionsForRole };
