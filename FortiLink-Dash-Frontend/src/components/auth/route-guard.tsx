'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/contexts/auth-context';

type Props = {
  permission: string | string[];
  children: React.ReactNode;
  fallbackHref?: string;
};

export function RouteGuard({ permission, children, fallbackHref = '/dashboard' }: Props) {
  const { loading, hasPermission } = useAuth();
  const router = useRouter();
  const required = Array.isArray(permission) ? permission : [permission];
  const allowed = () => required.some((p) => hasPermission(p));

  useEffect(() => {
    if (loading) return;
    if (!allowed()) {
      router.replace(fallbackHref);
    }
  }, [loading, hasPermission, permission, router, fallbackHref]);

  if (loading) {
    return (
      <div className="flex min-h-[40vh] items-center justify-center text-muted-foreground text-sm">
        Verificando permisos…
      </div>
    );
  }

  if (!allowed()) {
    return null;
  }

  return <>{children}</>;
}
