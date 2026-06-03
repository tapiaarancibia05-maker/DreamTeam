'use client';

import { useEffect } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { useAuth } from '@/contexts/auth-context';
import { canAccessPath, homeRouteForUser } from '@/lib/auth/route-permissions';

type Props = {
  children: React.ReactNode;
};

/** Refuerzo cliente: redirige si la URL no coincide con permisos (sesión ya cargada). */
export function DashboardAccessGuard({ children }: Props) {
  const { user, loading } = useAuth();
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    if (loading || !user) return;
    if (!canAccessPath(user, pathname)) {
      router.replace(homeRouteForUser(user));
    }
  }, [loading, user, pathname, router]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center text-muted-foreground">
        Cargando sesion…
      </div>
    );
  }

  if (!user) {
    return null;
  }

  if (!canAccessPath(user, pathname)) {
    return null;
  }

  return <>{children}</>;
}
