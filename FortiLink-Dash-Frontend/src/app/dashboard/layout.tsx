"use client";

import { useState, type ComponentType } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  LayoutDashboard,
  Settings,
  Users,
  Network,
  PanelLeftClose,
  PanelLeftOpen,
  Menu,
  LogOut,
  Shield,
  Building2,
  Server,
} from "lucide-react";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { AuthProvider, useAuth } from "@/contexts/auth-context";
import { DashboardAccessGuard } from "@/components/auth/dashboard-access-guard";
import { homeRouteForUser } from "@/lib/auth/home-route";
import {
  NAV_CONFIG_ITEMS,
  NAV_MENU_ITEMS,
  visibleNavItems,
  type NavItemDef,
} from "@/lib/auth/route-permissions";
import { ROLE_LABELS } from "@/lib/auth/permissions";
import { SecurityAlertWatchdog } from "@/components/soc/security-alert-watchdog";

type Props = {
  children: React.ReactNode;
};

const NAV_ICONS: Record<string, ComponentType<{ className?: string }>> = {
  datacenter: Building2,
  analytics: BarChart3,
  soc: Shield,
  fortigate: LayoutDashboard,
  cisco: Server,
  "dash-users": Users,
  "net-users": Network,
};

function navIcon(id: string) {
  const Icon = NAV_ICONS[id] ?? LayoutDashboard;
  return <Icon className="h-4 w-4" />;
}

function isNavActive(pathname: string, href: string): boolean {
  if (href === "/dashboard") return pathname === "/dashboard";
  return pathname === href || pathname.startsWith(`${href}/`);
}

function DashboardShell({ children }: Props) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);

  const navBase =
    "flex items-center gap-2 rounded-xl border border-transparent px-3 py-2.5 text-sm transition-all hover:border-border/50 hover:bg-secondary/70";
  const navActive = "border-primary/40 bg-primary/10 text-primary";

  const mainNav = user ? visibleNavItems(user, NAV_MENU_ITEMS) : [];
  const configNav = user ? visibleNavItems(user, NAV_CONFIG_ITEMS) : [];
  const showConfig = configNav.length > 0;
  const configActive = configNav.some((item) => isNavActive(pathname, item.href));
  const homeHref = user ? homeRouteForUser(user) : "/dashboard/analytics";

  const renderNavLink = (item: NavItemDef, compact = false) => {
    const active = isNavActive(pathname, item.href);
    if (compact) {
      return (
        <Tooltip key={item.id}>
          <TooltipTrigger asChild>
            <Link
              href={item.href}
              className={`flex h-11 items-center justify-center rounded-xl border transition-all hover:bg-secondary/70 ${
                active ? "border-primary/40 bg-primary/10 text-primary" : "border-border/40"
              }`}
            >
              {navIcon(item.id)}
            </Link>
          </TooltipTrigger>
          <TooltipContent side="right">{item.label}</TooltipContent>
        </Tooltip>
      );
    }
    return (
      <Link key={item.id} href={item.href} className={`${navBase} ${active ? navActive : ""}`}>
        {navIcon(item.id)}
        {item.label}
      </Link>
    );
  };

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background text-muted-foreground">
        Cargando sesion…
      </div>
    );
  }

  if (!user) {
    router.replace("/login");
    return null;
  }

  return (
    <div className="flex min-h-screen w-full bg-background overflow-hidden">
      <aside
        className={`shrink-0 border-r border-border/60 bg-card/50 px-3 py-4 backdrop-blur-md transition-all duration-300 ${
          isSidebarOpen ? "w-72" : "w-20"
        }`}
      >
        <div className="mb-5">
          <button
            type="button"
            onClick={() => setIsSidebarOpen((prev) => !prev)}
            className={`flex w-full items-center rounded-xl border border-border/60 bg-background/50 px-2.5 py-2 text-sm font-medium hover:bg-secondary/70 ${
              isSidebarOpen ? "justify-between" : "justify-center"
            }`}
          >
            {isSidebarOpen ? (
              <>
                <span className="inline-flex items-center gap-2">
                  <Menu className="h-4 w-4" />
                  Menu
                </span>
                <PanelLeftClose className="h-4 w-4" />
              </>
            ) : (
              <PanelLeftOpen className="h-4 w-4" />
            )}
          </button>
        </div>

        {isSidebarOpen ? (
          <>
            <div className="mb-5">
              <div className="text-xs uppercase tracking-wider text-muted-foreground">Navegacion</div>
              <Link href={homeHref} className="mt-1 block text-lg font-semibold hover:text-primary transition-colors">
                FortiLink Dash
              </Link>
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <span className="text-xs text-muted-foreground">{user.username}</span>
                <Badge variant="outline" className="text-[10px]">
                  {ROLE_LABELS[user.role]}
                </Badge>
              </div>
            </div>
            <nav className="space-y-2">
              {mainNav.map((item) => renderNavLink(item))}

              {showConfig && (
                <details className="rounded-xl border border-border/60 bg-background/40 p-2" open={configActive}>
                  <summary className="mb-1 flex cursor-pointer list-none items-center justify-between gap-2 px-1 py-1 text-sm font-medium text-foreground">
                    <span className="inline-flex items-center gap-2">
                      <Settings className="h-4 w-4" />
                      Configuracion
                    </span>
                    <span className="text-xs text-muted-foreground">▼</span>
                  </summary>
                  <div>
                    {configNav.map((item) => (
                      <Link
                        key={item.id}
                        href={item.href}
                        className={`mt-1 flex items-center gap-2 rounded-lg px-2 py-2 text-sm transition-all hover:bg-secondary/70 ${
                          isNavActive(pathname, item.href)
                            ? "bg-primary/10 text-primary"
                            : "text-muted-foreground"
                        }`}
                      >
                        {navIcon(item.id)}
                        {item.label}
                      </Link>
                    ))}
                  </div>
                </details>
              )}
            </nav>
            <Button variant="ghost" size="sm" className="mt-6 w-full justify-start" onClick={logout}>
              <LogOut className="h-4 w-4 mr-2" />
              Cerrar sesion
            </Button>
          </>
        ) : (
          <TooltipProvider>
            <nav className="space-y-2">
              {mainNav.map((item) => renderNavLink(item, true))}
              {configNav.map((item) => renderNavLink(item, true))}
            </nav>
          </TooltipProvider>
        )}
      </aside>
      <main className="flex-1 min-w-0">{children}</main>
      <SecurityAlertWatchdog />
    </div>
  );
}

export default function DashboardLayout({ children }: Props) {
  return (
    <AuthProvider>
      <DashboardShell>
        <DashboardAccessGuard>{children}</DashboardAccessGuard>
      </DashboardShell>
    </AuthProvider>
  );
}
