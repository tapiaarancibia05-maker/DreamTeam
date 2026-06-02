'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/contexts/auth-context';

type Props = {
  permission: string;
  children: React.ReactNode;
  fallbackHref?: string;
};

export function RouteGuard({ permission, children, fallbackHref = '/dashboard' }: Props) {
  const { loading, hasPermission } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (loading) return;
    if (!hasPermission(permission)) {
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

  if (!hasPermission(permission)) {
    return null;
  }

  return <>{children}</>;
}
