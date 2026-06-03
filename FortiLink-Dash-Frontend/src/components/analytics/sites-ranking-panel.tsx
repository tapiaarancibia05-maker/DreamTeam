"use client";

import { formatBytes } from "./chart-primitives";
import { colorAt } from "./chart-theme";

export type SiteRankSite = { site: string; visits: number; bytes: number; pct: number };
export type SiteRankingUser = {
  user_label: string;
  total_visits: number;
  sites: SiteRankSite[];
};

function userInitials(label: string): string {
  const local = label.split("@")[0] || label;
  const parts = local.split(/[._-]+/).filter(Boolean);
  if (parts.length >= 2) return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  return local.slice(0, 2).toUpperCase();
}

function shortUserLabel(label: string): string {
  const at = label.indexOf("@");
  if (at <= 0) return label;
  return label.slice(0, at);
}

export function SitesRankingPanel({ users }: { users: SiteRankingUser[] }) {
  return (
    <div className="grid gap-5 md:grid-cols-2">
      {users.map((user, ui) => (
        <div
          key={user.user_label}
          className="group rounded-2xl border border-border/50 bg-gradient-to-b from-muted/25 to-transparent p-4 shadow-sm transition-all hover:border-primary/30 hover:shadow-md"
        >
          <div className="mb-4 flex items-center gap-3">
            <div
              className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl text-sm font-bold text-white shadow-lg transition-transform group-hover:scale-105"
              style={{ backgroundColor: colorAt(ui) }}
            >
              {userInitials(user.user_label)}
            </div>
            <div className="min-w-0">
              <p className="truncate font-semibold">{shortUserLabel(user.user_label)}</p>
              <p className="text-xs text-muted-foreground">
                {user.total_visits.toLocaleString()} visitas · {user.sites.length} sitios
              </p>
            </div>
          </div>
          <div className="space-y-3">
            {user.sites.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                Sin sitios en este período. Navega tras autenticarte en el portal cautivo.
              </p>
            ) : null}
            {user.sites.map((site, si) => (
              <div key={`${user.user_label}-${site.site}`}>
                <div className="mb-1.5 flex items-baseline justify-between gap-2 text-sm">
                  <span className="truncate font-medium" title={site.site}>
                    {site.site}
                  </span>
                  <span className="shrink-0 tabular-nums text-xs text-muted-foreground">
                    {site.visits.toLocaleString()} · {site.pct}%
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-muted/80">
                  <div
                    className="h-full rounded-full transition-all duration-500 ease-out"
                    style={{
                      width: `${Math.max(site.pct, 3)}%`,
                      background: `linear-gradient(90deg, ${colorAt(ui + si)}, ${colorAt(ui + si + 1)})`,
                    }}
                    title={formatBytes(site.bytes)}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
