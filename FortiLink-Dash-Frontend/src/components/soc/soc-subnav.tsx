'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';
import { ShieldCheck, Ban, ShieldAlert } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { fetchAlertsSummary } from '@/lib/soc/api';

const links = [
  { href: '/dashboard/soc/compliance', label: 'Cumplimiento', icon: ShieldCheck },
  { href: '/dashboard/soc/blocks', label: 'Bloqueos', icon: Ban },
  { href: '/dashboard/soc/alerts', label: 'Alertas', icon: ShieldAlert, badge: true },
] as const;

export function SocSubnav() {
  const pathname = usePathname();
  const [openHigh, setOpenHigh] = useState(0);

  useEffect(() => {
    let cancelled = false;
    fetchAlertsSummary()
      .then((s) => {
        if (!cancelled) setOpenHigh(s.openHigh);
      })
      .catch(() => {
        if (!cancelled) setOpenHigh(0);
      });
    return () => {
      cancelled = true;
    };
  }, [pathname]);

  return (
    <nav className="flex flex-wrap gap-2 border-b border-border/60 pb-4">
      {links.map(({ href, label, icon: Icon, ...rest }) => {
        const active = pathname === href || pathname.startsWith(`${href}/`);
        const showBadge = 'badge' in rest && openHigh > 0 && href.includes('alerts');
        return (
          <Link
            key={href}
            href={href}
            className={`inline-flex items-center gap-2 rounded-xl border px-4 py-2 text-sm font-medium transition-all ${
              active
                ? 'border-primary/40 bg-primary/10 text-primary'
                : 'border-border/50 text-muted-foreground hover:bg-secondary/70 hover:text-foreground'
            }`}
          >
            <Icon className="h-4 w-4" />
            {label}
            {showBadge && (
              <Badge variant="destructive" className="h-5 min-w-5 px-1.5 text-[10px]">
                {openHigh}
              </Badge>
            )}
          </Link>
        );
      })}
    </nav>
  );
}
