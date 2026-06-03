"use client";

import { useState } from "react";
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
} from "lucide-react";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { AuthProvider, useAuth } from "@/contexts/auth-context";
import { homeRouteForUser } from "@/lib/auth/home-route";
import { ROLE_LABELS } from "@/lib/auth/permissions";

type Props = {
  children: React.ReactNode;
};

function DashboardShell({ children }: Props) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading, logout, hasPermission } = useAuth();
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);

  const dashboardActive = pathname === "/dashboard";
  const analyticsActive = pathname.startsWith("/dashboard/analytics");
  const socActive = pathname.startsWith("/dashboard/soc");
  const configActive = pathname.startsWith("/dashboard/configuracion");

  const showAnalytics = hasPermission("analytics:view");
  const showSoc = hasPermission("soc:view");
  const showConfig = hasPermission("dashboard_users:manage") || hasPermission("network_users:manage");
  const showDashboardUsers = hasPermission("dashboard_users:manage");
  const showNetworkUsers = hasPermission("network_users:manage");
  const homeHref = user ? homeRouteForUser(user) : "/dashboard/analytics";

  const navBase =
    "flex items-center gap-2 rounded-xl border border-transparent px-3 py-2.5 text-sm transition-all hover:border-border/50 hover:bg-secondary/70";
  const navActive = "border-primary/40 bg-primary/10 text-primary";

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
              {showAnalytics && (
                <Link href="/dashboard/analytics" className={`${navBase} ${analyticsActive ? navActive : ""}`}>
                  <BarChart3 className="h-4 w-4" />
                  Analytics de red
                </Link>
              )}
              {showSoc && (
                <Link href="/dashboard/soc/compliance" className={`${navBase} ${socActive ? navActive : ""}`}>
                  <Shield className="h-4 w-4" />
                  SOC
                </Link>
              )}
              <Link href="/dashboard" className={`${navBase} ${dashboardActive ? navActive : ""}`}>
                <LayoutDashboard className="h-4 w-4" />
                FortiGate
              </Link>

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
                    {showDashboardUsers && (
                      <Link
                        href="/dashboard/configuracion/usuarios-dashboard"
                        className={`flex items-center gap-2 rounded-lg px-2 py-2 text-sm transition-all hover:bg-secondary/70 ${
                          pathname === "/dashboard/configuracion/usuarios-dashboard"
                            ? "bg-primary/10 text-primary"
                            : "text-muted-foreground"
                        }`}
                      >
                        <Users className="h-4 w-4" />
                        Usuarios Dashboard
                      </Link>
                    )}
                    {showNetworkUsers && (
                      <Link
                        href="/dashboard/configuracion/usuarios-red"
                        className={`mt-1 flex items-center gap-2 rounded-lg px-2 py-2 text-sm transition-all hover:bg-secondary/70 ${
                          pathname === "/dashboard/configuracion/usuarios-red"
                            ? "bg-primary/10 text-primary"
                            : "text-muted-foreground"
                        }`}
                      >
                        <Network className="h-4 w-4" />
                        Usuarios de red
                      </Link>
                    )}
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
              {showAnalytics && (
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Link
                      href="/dashboard/analytics"
                      className={`flex h-11 items-center justify-center rounded-xl border transition-all hover:bg-secondary/70 ${
                        analyticsActive ? "border-primary/40 bg-primary/10 text-primary" : "border-border/40"
                      }`}
                    >
                      <BarChart3 className="h-4 w-4" />
                    </Link>
                  </TooltipTrigger>
                  <TooltipContent side="right">Analytics de red</TooltipContent>
                </Tooltip>
              )}

              {showSoc && (
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Link
                      href="/dashboard/soc/compliance"
                      className={`flex h-11 items-center justify-center rounded-xl border transition-all hover:bg-secondary/70 ${
                        socActive ? "border-primary/40 bg-primary/10 text-primary" : "border-border/40"
                      }`}
                    >
                      <Shield className="h-4 w-4" />
                    </Link>
                  </TooltipTrigger>
                  <TooltipContent side="right">SOC</TooltipContent>
                </Tooltip>
              )}

              <Tooltip>
                <TooltipTrigger asChild>
                  <Link
                    href="/dashboard"
                    className={`flex h-11 items-center justify-center rounded-xl border transition-all hover:bg-secondary/70 ${
                      dashboardActive ? "border-primary/40 bg-primary/10 text-primary" : "border-border/40"
                    }`}
                  >
                    <LayoutDashboard className="h-4 w-4" />
                  </Link>
                </TooltipTrigger>
                <TooltipContent side="right">FortiGate</TooltipContent>
              </Tooltip>

              {showNetworkUsers && (
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Link
                      href="/dashboard/configuracion/usuarios-red"
                      className={`flex h-11 items-center justify-center rounded-xl border transition-all hover:bg-secondary/70 ${
                        configActive ? "border-primary/40 bg-primary/10 text-primary" : "border-border/40"
                      }`}
                    >
                      <Network className="h-4 w-4" />
                    </Link>
                  </TooltipTrigger>
                  <TooltipContent side="right">Usuarios de red</TooltipContent>
                </Tooltip>
              )}

              {showDashboardUsers && (
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Link
                      href="/dashboard/configuracion/usuarios-dashboard"
                      className={`flex h-11 items-center justify-center rounded-xl border transition-all hover:bg-secondary/70 ${
                        pathname === "/dashboard/configuracion/usuarios-dashboard"
                          ? "border-primary/40 bg-primary/10 text-primary"
                          : "border-border/40"
                      }`}
                    >
                      <Users className="h-4 w-4" />
                    </Link>
                  </TooltipTrigger>
                  <TooltipContent side="right">Usuarios Dashboard</TooltipContent>
                </Tooltip>
              )}
            </nav>
          </TooltipProvider>
        )}
      </aside>
      <main className="flex-1 min-w-0">{children}</main>
    </div>
  );
}

export default function DashboardLayout({ children }: Props) {
  return (
    <AuthProvider>
      <DashboardShell>{children}</DashboardShell>
    </AuthProvider>
  );
}
