'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/contexts/auth-context';
import { canAccessPath, fallbackRouteForUser } from '@/lib/auth/route-permissions';

type Props = {
  permission: string | string[];
  children: React.ReactNode;
  fallbackHref?: string;
};

export function RouteGuard({ permission, children, fallbackHref }: Props) {
  const { loading, hasPermission, user } = useAuth();
  const router = useRouter();
  const required = Array.isArray(permission) ? permission : [permission];
  const allowed = required.some((p) => hasPermission(p));
  const fallback = fallbackHref ?? (user ? fallbackRouteForUser(user) : '/dashboard');

  useEffect(() => {
    if (loading) return;
    if (!allowed) {
      router.replace(fallback);
    }
  }, [loading, allowed, router, fallback]);

  if (loading) {
    return (
      <div className="flex min-h-[40vh] items-center justify-center text-muted-foreground text-sm">
        Verificando permisos…
      </div>
    );
  }

  if (!allowed) {
    return null;
  }

  return <>{children}</>;
}
