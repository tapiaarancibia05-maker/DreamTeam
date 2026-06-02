"use client";

import type { ReactNode } from "react";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  Treemap,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Skeleton } from "@/components/ui/skeleton";

type Summary = {
  sessions: number;
  total_bytes: number;
  unique_users: number;
  unique_destinations: number;
};

type NamedMetric = { label: string; sessions?: number; visits?: number; bytes: number; sites?: number };
type ChartRow = { label: string; name: string; value: number };
type SiteRankSite = { site: string; visits: number; bytes: number; pct: number };
type SiteRankingUser = {
  user_label: string;
  total_visits: number;
  sites: SiteRankSite[];
};

const COLORS = ["#3b82f6", "#22c55e", "#f59e0b", "#ef4444", "#8b5cf6", "#06b6d4", "#ec4899", "#84cc16"];

function formatBytes(n: number): string {
  if (!n || n < 1) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  const i = Math.min(Math.floor(Math.log(n) / Math.log(1024)), units.length - 1);
  return `${(n / 1024 ** i).toFixed(1)} ${units[i]}`;
}

import { apiFetch } from "@/lib/auth/api";
import { RouteGuard } from "@/components/auth/route-guard";

async function fetchJson<T>(path: string): Promise<T> {
  const res = await apiFetch(path, { cache: "no-store" });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error((body as { error?: string }).error || `Error ${res.status}`);
  }
  return res.json() as Promise<T>;
}

function AnalyticsPageContent() {
  const [days, setDays] = useState(7);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [services, setServices] = useState<ChartRow[]>([]);
  const [domains, setDomains] = useState<ChartRow[]>([]);
  const [bandwidth, setBandwidth] = useState<
    { bucket: string; bucket_label?: string; total_bytes: number }[]
  >([]);
  const [usersSites, setUsersSites] = useState<{ name: string; size: number }[]>([]);
  const [sitesRanking, setSitesRanking] = useState<SiteRankingUser[]>([]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const q = `days=${days}`;
      const [sum, svc, dom, bw, usr, rank] = await Promise.all([
        fetchJson<Summary>(`/api/analytics/summary?${q}`),
        fetchJson<{ items: NamedMetric[] }>(`/api/analytics/services?${q}&limit=10`),
        fetchJson<{ items: NamedMetric[] }>(`/api/analytics/domains?${q}&limit=12`),
        fetchJson<{ items: { bucket: string; bucket_label?: string; total_bytes: number }[] }>(
          `/api/analytics/bandwidth?${q}&granularity=${days === 1 ? "hour" : "day"}`,
        ),
        fetchJson<{ items: NamedMetric[] }>(`/api/analytics/users-sites?${q}&limit=12`),
        fetchJson<{ users: SiteRankingUser[] }>(`/api/analytics/sites-ranking?${q}&limit=80&per_user=8`),
      ]);
      setSummary(sum);
      setServices(
        svc.items.map((i) => ({
          label: i.label,
          name: i.label,
          value: Number(i.bytes) || Number(i.sessions) || 0,
        })),
      );
      setDomains(
        dom.items.map((i) => ({
          label: i.label,
          name: i.label,
          value: Number(i.visits) || 0,
        })),
      );
      setBandwidth(bw.items);
      setUsersSites(
        usr.items.map((i) => ({
          name: i.label,
          size: Number(i.sites) || 1,
        })),
      );
      setSitesRanking(
        (rank.users || []).map((u) => ({
          user_label: u.user_label,
          total_visits: Number(u.total_visits) || 0,
          sites: (u.sites || []).map((s) => ({
            site: s.site,
            visits: Number(s.visits) || 0,
            bytes: Number(s.bytes) || 0,
            pct: Number(s.pct) || 0,
          })),
        })),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudieron cargar los datos");
    } finally {
      setLoading(false);
    }
  }, [days]);

  useEffect(() => {
    void load();
  }, [load]);

  const treemapChildren = useMemo(
    () => usersSites.map((u) => ({ name: u.name, size: u.size })),
    [usersSites],
  );

  return (
    <div className="flex flex-col gap-6 p-6 md:p-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Analytics de red</h1>
          <p className="text-sm text-muted-foreground">
            Tráfico FortiGate parseado desde syslog (sesiones, servicios, dominios y usuarios).
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {[1, 7, 30].map((d) => (
            <Button key={d} variant={days === d ? "default" : "outline"} size="sm" onClick={() => setDays(d)}>
              {d === 1 ? "24 h" : `${d} días`}
            </Button>
          ))}
          <Button variant="secondary" size="sm" onClick={() => void load()} disabled={loading}>
            Actualizar
          </Button>
        </div>
      </header>

      {error && (
        <Alert variant="destructive">
          <AlertTitle>Sin datos de analytics</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {loading || !summary ? (
          Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-24 rounded-xl" />)
        ) : (
          <>
            <StatCard title="Sesiones" value={String(summary.sessions)} />
            <StatCard title="Tráfico total" value={formatBytes(Number(summary.total_bytes))} />
            <StatCard
              title="Usuarios únicos"
              value={String(summary.unique_users)}
              hint={
                days === 1 && Number(summary.unique_users) === 0
                  ? "En 24 h no hay logs con usuario. Prueba 7 días."
                  : undefined
              }
            />
            <StatCard title="Destinos" value={String(summary.unique_destinations)} />
          </>
        )}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <ChartCard title="Servicios más utilizados" description="Volumen por servicio (bytes)">
          {loading ? (
            <Skeleton className="h-72" />
          ) : (
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie data={services} dataKey="value" nameKey="name" innerRadius={55} outerRadius={95} paddingAngle={2}>
                  {services.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(v: number) => formatBytes(v)} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          )}
        </ChartCard>

        <ChartCard
          title="Sitios más visitados por usuario"
          description="Dominios reales (dstname del FortiGate). Cada barra es el % de visitas de ese usuario a ese sitio."
          className="lg:col-span-2"
        >
          {loading ? (
            <Skeleton className="h-80" />
          ) : sitesRanking.length === 0 ? (
            <p className="py-12 text-center text-sm text-muted-foreground">
              Sin dominios con usuario en este período. Autentícate en el portal (lan2/lan3) y navega; los nombres de sitio
              vienen del campo dstname del FortiGate.
            </p>
          ) : (
            <SitesRankingPanel users={sitesRanking} />
          )}
        </ChartCard>

        <ChartCard title="Destinos más visitados" description="Conteo global de sesiones por dominio o IP (todos los usuarios)">
          {loading ? (
            <Skeleton className="h-72" />
          ) : (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={domains} layout="vertical" margin={{ left: 8, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis type="number" />
                <YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="value" fill="#3b82f6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartCard>

        <ChartCard
          title="Banda ancha en el tiempo"
          description={
            days === 1
              ? "Tráfico por hora (UTC). Periodos sin logs se muestran en cero."
              : "Tráfico por día. Periodos sin actividad se muestran en cero."
          }
          className="lg:col-span-2"
        >
          {loading ? (
            <Skeleton className="h-72" />
          ) : bandwidth.length === 0 ? (
            <p className="py-12 text-center text-sm text-muted-foreground">Sin datos de banda ancha en el período.</p>
          ) : (
            <ResponsiveContainer width="100%" height={320}>
              <LineChart data={bandwidth} margin={{ bottom: 8, left: 4, right: 12 }}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis
                  dataKey="bucket_label"
                  tick={{ fontSize: 10 }}
                  interval={days === 1 ? 2 : 0}
                  angle={days === 1 ? -35 : 0}
                  textAnchor={days === 1 ? "end" : "middle"}
                  height={days === 1 ? 52 : 28}
                />
                <YAxis
                  tickFormatter={(v) => formatBytes(Number(v))}
                  width={72}
                  domain={[0, (dataMax: number) => Math.max(dataMax * 1.1, 1)]}
                />
                <Tooltip
                  formatter={(v: number) => formatBytes(v)}
                  labelFormatter={(_, payload) => {
                    const row = payload?.[0]?.payload as { bucket?: string } | undefined;
                    return row?.bucket ?? "";
                  }}
                />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="total_bytes"
                  name="Total"
                  stroke="#22c55e"
                  strokeWidth={2}
                  dot={days === 1 ? { r: 2 } : false}
                  activeDot={{ r: 4 }}
                  connectNulls={false}
                />
              </LineChart>
            </ResponsiveContainer>
          )}
        </ChartCard>

        <ChartCard title="Usuarios con más sitios" description="Sitios distintos por usuario" className="lg:col-span-2">
          {loading ? (
            <Skeleton className="h-72" />
          ) : usersSites.length === 0 ? (
            <p className="py-12 text-center text-sm text-muted-foreground">Sin usuarios en el período seleccionado.</p>
          ) : (
            <ResponsiveContainer width="100%" height={320}>
              <Treemap
                data={treemapChildren}
                dataKey="size"
                nameKey="name"
                stroke="#0f172a"
                fill="#3b82f6"
                content={<TreemapContent />}
              />
            </ResponsiveContainer>
          )}
        </ChartCard>
      </div>
    </div>
  );
}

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

function SitesRankingPanel({ users }: { users: SiteRankingUser[] }) {
  return (
    <div className="grid gap-5 md:grid-cols-2">
      {users.map((user, ui) => (
        <div
          key={user.user_label}
          className="rounded-xl border border-border/80 bg-muted/20 p-4 shadow-sm"
        >
          <div className="mb-4 flex items-center gap-3">
            <div
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-sm font-bold text-white"
              style={{ backgroundColor: COLORS[ui % COLORS.length] }}
            >
              {userInitials(user.user_label)}
            </div>
            <div className="min-w-0">
              <p className="truncate font-semibold">{shortUserLabel(user.user_label)}</p>
              <p className="text-xs text-muted-foreground">
                {user.total_visits.toLocaleString()} visitas · {user.sites.length} sitios principales
              </p>
            </div>
          </div>
          <div className="space-y-3">
            {user.sites.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                Sin sitios web en este período. Autentícate en el portal (lan2/lan3) y navega unos minutos.
              </p>
            ) : null}
            {user.sites.map((site, si) => (
              <div key={`${user.user_label}-${site.site}`}>
                <div className="mb-1 flex items-baseline justify-between gap-2 text-sm">
                  <span className="truncate font-medium" title={site.site}>
                    {site.site}
                  </span>
                  <span className="shrink-0 tabular-nums text-muted-foreground">
                    {site.visits.toLocaleString()} · {site.pct}%
                  </span>
                </div>
                <div className="h-2.5 overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full rounded-full transition-all"
                    style={{
                      width: `${Math.max(site.pct, 2)}%`,
                      backgroundColor: COLORS[(ui + si) % COLORS.length],
                    }}
                    title={`${formatBytes(site.bytes)} transferidos`}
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

function StatCard({ title, value, hint }: { title: string; value: string; hint?: string }) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardDescription>{title}</CardDescription>
        <CardTitle className="text-2xl">{value}</CardTitle>
        {hint ? <p className="mt-1 text-xs text-muted-foreground">{hint}</p> : null}
      </CardHeader>
    </Card>
  );
}

export default function AnalyticsPage() {
  return (
    <RouteGuard permission="analytics:view">
      <AnalyticsPageContent />
    </RouteGuard>
  );
}

function ChartCard({
  title,
  description,
  children,
  className,
}: {
  title: string;
  description: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <Card className={className}>
      <CardHeader>
        <CardTitle className="text-lg">{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  );
}

function TreemapContent(props: {
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  name?: string;
  index?: number;
}) {
  const { x = 0, y = 0, width = 0, height = 0, name, index = 0 } = props;
  if (width < 48 || height < 28) return null;

  const label = name && name.length > 24 ? `${name.slice(0, 22)}…` : name;
  const labelBarHeight = Math.min(26, height);

  return (
    <g>
      <rect
        x={x}
        y={y}
        width={width}
        height={height}
        fill={COLORS[index % COLORS.length]}
        stroke="#0f172a"
        strokeWidth={1}
        rx={4}
      />
      {label ? (
        <>
          <rect
            x={x}
            y={y}
            width={width}
            height={labelBarHeight}
            fill="rgba(15, 23, 42, 0.72)"
            rx={4}
          />
          <text
            x={x + 8}
            y={y + 17}
            fill="#f8fafc"
            fontSize={12}
            fontWeight={700}
            stroke="rgba(15, 23, 42, 0.35)"
            strokeWidth={0.4}
            paintOrder="stroke fill"
            style={{ pointerEvents: "none" }}
          >
            {label}
          </text>
        </>
      ) : null}
    </g>
  );
}
