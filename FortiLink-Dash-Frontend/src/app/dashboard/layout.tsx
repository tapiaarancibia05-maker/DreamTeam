"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { BarChart3, LayoutDashboard, Settings, Users, Network, PanelLeftClose, PanelLeftOpen, Menu } from "lucide-react";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";

type Props = {
  children: React.ReactNode;
};

export default function DashboardLayout({ children }: Props) {
  const pathname = usePathname();
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const dashboardActive = pathname === "/dashboard";
  const analyticsActive = pathname.startsWith("/dashboard/analytics");
  const configActive = pathname.startsWith("/dashboard/configuracion");

  const navBase =
    "flex items-center rounded-xl border border-transparent px-3 py-2.5 text-sm transition-all hover:border-border/50 hover:bg-secondary/70";
  const navActive = "border-primary/40 bg-primary/10 text-primary";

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
              <div className="mt-1 text-lg font-semibold">FortiLink Dash</div>
            </div>
            <nav className="space-y-2">
              <Link href="/dashboard" className={`${navBase} ${dashboardActive ? navActive : ""}`}>
                <LayoutDashboard className="h-4 w-4" />
                Dashboard
              </Link>
              <Link href="/dashboard/analytics" className={`${navBase} ${analyticsActive ? navActive : ""}`}>
                <BarChart3 className="h-4 w-4" />
                Analytics
              </Link>

              <details className="rounded-xl border border-border/60 bg-background/40 p-2" open={configActive}>
                <summary className="mb-1 flex cursor-pointer list-none items-center justify-between gap-2 px-1 py-1 text-sm font-medium text-foreground">
                  <span className="inline-flex items-center gap-2">
                    <Settings className="h-4 w-4" />
                    Configuracion
                  </span>
                  <span className="text-xs text-muted-foreground">▼</span>
                </summary>
                <div>
                  <Link
                    href="/dashboard/configuracion/usuarios-dashboard"
                    className={`flex items-center gap-2 rounded-lg px-2 py-2 text-sm transition-all hover:bg-secondary/70 ${
                      pathname === "/dashboard/configuracion/usuarios-dashboard" ? "bg-primary/10 text-primary" : "text-muted-foreground"
                    }`}
                  >
                    <Users className="h-4 w-4" />
                    Usuarios Dashboard
                  </Link>
                  <Link
                    href="/dashboard/configuracion/usuarios-red"
                    className={`mt-1 flex items-center gap-2 rounded-lg px-2 py-2 text-sm transition-all hover:bg-secondary/70 ${
                      pathname === "/dashboard/configuracion/usuarios-red" ? "bg-primary/10 text-primary" : "text-muted-foreground"
                    }`}
                  >
                    <Network className="h-4 w-4" />
                    Usuarios de red
                  </Link>
                </div>
              </details>
            </nav>
          </>
        ) : (
          <TooltipProvider>
            <nav className="space-y-2">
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
                <TooltipContent side="right">Dashboard</TooltipContent>
              </Tooltip>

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
                <TooltipContent side="right">Analytics</TooltipContent>
              </Tooltip>

              <Tooltip>
                <TooltipTrigger asChild>
                  <Link
                    href="/dashboard/configuracion/usuarios-dashboard"
                    className={`flex h-11 items-center justify-center rounded-xl border transition-all hover:bg-secondary/70 ${
                      configActive ? "border-primary/40 bg-primary/10 text-primary" : "border-border/40"
                    }`}
                  >
                    <Settings className="h-4 w-4" />
                  </Link>
                </TooltipTrigger>
                <TooltipContent side="right">Configuracion</TooltipContent>
              </Tooltip>
            </nav>
          </TooltipProvider>
        )}
      </aside>
      <main className="flex-1 min-w-0">{children}</main>
    </div>
  );
}
