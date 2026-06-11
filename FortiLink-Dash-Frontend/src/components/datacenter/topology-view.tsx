'use client';

import Link from 'next/link';
import { Cloud, Router, Server, ArrowRight, Building2 } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

type NodeProps = {
  href: string;
  title: string;
  subtitle: string;
  icon: React.ReactNode;
  accent: string;
};

function TopologyNode({ href, title, subtitle, icon, accent }: NodeProps) {
  return (
    <Link href={href} className="group block focus:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded-2xl">
      <Card
        className={`h-full border-2 transition-all duration-300 hover:shadow-lg hover:-translate-y-1 ${accent} border-border/60 bg-card/80 backdrop-blur-sm`}
      >
        <CardContent className="flex flex-col items-center justify-center gap-4 p-8 text-center min-h-[200px]">
          <div className="flex h-20 w-20 items-center justify-center rounded-2xl bg-background/80 shadow-inner transition-transform group-hover:scale-105">
            {icon}
          </div>
          <div>
            <p className="text-lg font-bold tracking-tight">{title}</p>
            <p className="mt-1 text-xs text-muted-foreground max-w-[180px]">{subtitle}</p>
          </div>
          <span className="text-xs font-medium text-primary opacity-0 group-hover:opacity-100 transition-opacity">
            Abrir panel →
          </span>
        </CardContent>
      </Card>
    </Link>
  );
}

export function TopologyView() {
  return (
    <div className="space-y-8">
      <header className="flex flex-col gap-2">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/15 text-primary">
            <Building2 className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-tight md:text-3xl">Data Center</h1>
            <p className="text-sm text-muted-foreground max-w-2xl">
              Topología del laboratorio: proveedor de internet, perímetro FortiGate y switch Cisco en lan5.
              Haz clic en un equipo para administrarlo.
            </p>
          </div>
        </div>
      </header>

      <div className="flex flex-col items-stretch gap-4 lg:flex-row lg:items-center lg:justify-center">
        <div className="flex-1 max-w-xs mx-auto w-full">
          <Card className="border-dashed border-border/80 bg-muted/20">
            <CardHeader className="pb-2 text-center">
              <CardTitle className="text-base">ISP / Internet</CardTitle>
              <CardDescription>Enlace WAN hacia el FortiGate</CardDescription>
            </CardHeader>
            <CardContent className="flex justify-center pb-6">
              <Cloud className="h-14 w-14 text-sky-400/90" strokeWidth={1.5} />
            </CardContent>
          </Card>
        </div>

        <ArrowRight className="hidden lg:block h-8 w-8 text-muted-foreground shrink-0" />
        <div className="flex justify-center lg:hidden py-1">
          <ArrowRight className="h-6 w-6 text-muted-foreground rotate-90" />
        </div>

        <div className="flex-1 max-w-xs mx-auto w-full">
          <TopologyNode
            href="/dashboard"
            title="FortiGate"
            subtitle="Firewall, políticas, portal cautivo y clientes LAN"
            icon={<Router className="h-12 w-12 text-orange-500" strokeWidth={1.5} />}
            accent="hover:border-orange-500/50"
          />
        </div>

        <ArrowRight className="hidden lg:block h-8 w-8 text-muted-foreground shrink-0" />
        <div className="flex justify-center lg:hidden py-1">
          <ArrowRight className="h-6 w-6 text-muted-foreground rotate-90" />
        </div>

        <div className="flex-1 max-w-xs mx-auto w-full">
          <TopologyNode
            href="/dashboard/cisco"
            title="Cisco Catalyst"
            subtitle="2960 lan5 — puertos físicos y gestión 192.168.50.10"
            icon={<Server className="h-12 w-12 text-emerald-500" strokeWidth={1.5} />}
            accent="hover:border-emerald-500/50"
          />
        </div>
      </div>

      <p className="text-center text-xs text-muted-foreground">
        Flujo: ISP → FortiGate (192.168.50.99 / lan5) → Switch Cisco (192.168.50.0/24)
      </p>
    </div>
  );
}
