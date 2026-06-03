"use client";

import { Activity, Globe, Network, Users } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { formatBytes } from "./chart-primitives";

type Summary = {
  sessions: number;
  total_bytes: number;
  unique_users: number;
  unique_destinations: number;
};

const STAT_CONFIG = [
  {
    key: "sessions" as const,
    title: "Sesiones",
    icon: Activity,
    gradient: "from-blue-500/20 to-blue-600/5",
    accent: "text-blue-400",
  },
  {
    key: "total_bytes" as const,
    title: "Tráfico total",
    icon: Network,
    gradient: "from-cyan-500/20 to-cyan-600/5",
    accent: "text-cyan-400",
    format: formatBytes,
  },
  {
    key: "unique_users" as const,
    title: "Usuarios únicos",
    icon: Users,
    gradient: "from-emerald-500/20 to-emerald-600/5",
    accent: "text-emerald-400",
  },
  {
    key: "unique_destinations" as const,
    title: "Destinos",
    icon: Globe,
    gradient: "from-violet-500/20 to-violet-600/5",
    accent: "text-violet-400",
  },
];

export function AnalyticsStats({
  summary,
  loading,
  days,
}: {
  summary: Summary | null;
  loading: boolean;
  days: number;
}) {
  if (loading || !summary) {
    return (
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <Skeleton key={i} className="h-28 rounded-2xl" />
        ))}
      </div>
    );
  }

  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {STAT_CONFIG.map((cfg) => {
        const Icon = cfg.icon;
        const raw = summary[cfg.key];
        const value = cfg.format ? cfg.format(Number(raw)) : String(raw);
        const hint =
          cfg.key === "unique_users" && days === 1 && Number(raw) === 0
            ? "Prueba 7 días si no hay usuario en 24 h"
            : undefined;

        return (
          <Card
            key={cfg.key}
            className={`relative overflow-hidden border-border/50 bg-gradient-to-br ${cfg.gradient} p-0 shadow-md transition-transform hover:scale-[1.02]`}
          >
            <div className="flex items-start gap-4 p-5">
              <div
                className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-background/40 ${cfg.accent}`}
              >
                <Icon className="h-5 w-5" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                  {cfg.title}
                </p>
                <p className="mt-1 truncate text-2xl font-bold tabular-nums tracking-tight">
                  {value}
                </p>
                {hint ? (
                  <p className="mt-1 text-[11px] leading-snug text-muted-foreground">{hint}</p>
                ) : null}
              </div>
            </div>
          </Card>
        );
      })}
    </div>
  );
}
