'use client';

import { Shield } from 'lucide-react';
import { RouteGuard } from '@/components/auth/route-guard';
import { SocSubnav } from '@/components/soc/soc-subnav';

export default function SocLayout({ children }: { children: React.ReactNode }) {
  return (
    <RouteGuard permission="soc:view" fallbackHref="/dashboard">
      <div className="flex flex-col gap-6 p-6 md:p-8">
        <header className="flex gap-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/15 text-primary">
            <Shield className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-tight md:text-3xl">SOC</h1>
            <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
              Cumplimiento del baseline FortiGate y bloqueos dinámicos (IP, URL) contra el dispositivo en
              producción.
            </p>
          </div>
        </header>
        <SocSubnav />
        {children}
      </div>
    </RouteGuard>
  );
}
