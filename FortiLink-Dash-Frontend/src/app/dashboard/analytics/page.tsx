"use client";

import { useCallback, useEffect, useState } from "react";
import { BarChart3, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useToast } from "@/hooks/use-toast";
import { apiFetch } from "@/lib/auth/api";
import { RouteGuard } from "@/components/auth/route-guard";
import { useAuth } from "@/contexts/auth-context";
import { enforceBlock } from "@/lib/soc/api";
import { AnalyticsStats } from "@/components/analytics/analytics-stats";
import {
  BandwidthAreaChart,
  DomainsBarChart,
  ServicesDonutChart,
  UsersTreemapChart,
  type ChartRow,
} from "@/components/analytics/analytics-charts";
import { ChartCard, ChartEmpty } from "@/components/analytics/chart-primitives";
import { SitesRankingPanel, type SiteRankingUser } from "@/components/analytics/sites-ranking-panel";
import { Skeleton } from "@/components/ui/skeleton";

type Summary = {
  sessions: number;
  total_bytes: number;
  unique_users: number;
  unique_destinations: number;
};

type NamedMetric = {
  label: string;
  sessions?: number;
  visits?: number;
  bytes: number;
  sites?: number;
  top_site?: string;
};

async function fetchJson<T>(path: string): Promise<T> {
  const res = await apiFetch(path, { cache: "no-store" });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error((body as { error?: string }).error || `Error ${res.status}`);
  }
  return res.json() as Promise<T>;
}

function AnalyticsPageContent() {
  const { hasPermission } = useAuth();
  const { toast } = useToast();
  const canBlock =
    hasPermission("soc:action") || hasPermission("dashboard:action");
  const [days, setDays] = useState(7);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [services, setServices] = useState<ChartRow[]>([]);
  const [domains, setDomains] = useState<ChartRow[]>([]);
  const [bandwidth, setBandwidth] = useState<
    { bucket: string; bucket_label?: string; total_bytes: number }[]
  >([]);
  const [usersSites, setUsersSites] = useState<
    { name: string; size: number; sites: number; visits: number }[]
  >([]);
  const [sitesRanking, setSitesRanking] = useState<SiteRankingUser[]>([]);

  const handleBlockSite = useCallback(
    async (_userLabel: string, site: string) => {
      if (!confirm(`¿Bloquear el dominio ${site} en FortiGate?`)) return;
      try {
        const res = await enforceBlock({
          block_type: "url",
          target: site,
          comment: `Analytics: sitio ${site}`,
        });
        toast({ title: "Dominio bloqueado", description: res.message });
      } catch (e) {
        toast({
          title: "Error al bloquear",
          description: e instanceof Error ? e.message : "",
          variant: "destructive",
        });
      }
    },
    [toast],
  );

  const handleBlockUser = useCallback(
    async (userLabel: string) => {
      if (
        !confirm(
          `¿Bloquear usuario ${userLabel}? Se desactiva en portal cautivo y se bloquea su IP si está en analytics.`,
        )
      )
        return;
      try {
        const res = await enforceBlock({
          block_type: "user",
          target: userLabel,
          comment: `Analytics: usuario ${userLabel}`,
        });
        toast({ title: "Usuario bloqueado", description: res.message });
      } catch (e) {
        toast({
          title: "Error al bloquear",
          description: e instanceof Error ? e.message : "",
          variant: "destructive",
        });
      }
    },
    [toast],
  );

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
          sites: Number(i.sites) || 0,
          size: Number(i.sites) || 1,
          visits: Number(i.sessions) || 0,
          topSite: i.top_site || undefined,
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

  return (
    <div className="flex flex-col gap-8 p-6 md:p-8">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="flex gap-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/15 text-primary">
            <BarChart3 className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-tight md:text-3xl">Analytics de red</h1>
            <p className="mt-1 max-w-xl text-sm text-muted-foreground">
              Tráfico FortiGate desde syslog: sesiones, servicios, destinos y actividad por usuario.
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <Tabs
            value={String(days)}
            onValueChange={(v) => setDays(Number(v))}
            className="w-auto"
          >
            <TabsList className="grid h-9 grid-cols-3 bg-muted/50">
              <TabsTrigger value="1" className="text-xs sm:text-sm">
                24 h
              </TabsTrigger>
              <TabsTrigger value="7" className="text-xs sm:text-sm">
                7 días
              </TabsTrigger>
              <TabsTrigger value="30" className="text-xs sm:text-sm">
                30 días
              </TabsTrigger>
            </TabsList>
          </Tabs>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => void load()}
            disabled={loading}
            className="gap-2"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            Actualizar
          </Button>
        </div>
      </header>

      {error ? (
        <Alert variant="destructive">
          <AlertTitle>Sin datos de analytics</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}

      <AnalyticsStats summary={summary} loading={loading} days={days} />

      <div className="grid gap-6 lg:grid-cols-2">
        <ServicesDonutChart data={services} loading={loading} />
        <DomainsBarChart data={domains} loading={loading} />

        <ChartCard
          title="Sitios por usuario"
          description="Dominios (dstname) y porcentaje de visitas por usuario del portal cautivo"
          className="lg:col-span-2"
        >
          {loading ? (
            <Skeleton className="h-80 rounded-xl" />
          ) : sitesRanking.length === 0 ? (
            <ChartEmpty message="Sin dominios con usuario en este período. Autentícate en lan3/lan4 y navega unos minutos." />
          ) : (
            <SitesRankingPanel
              users={sitesRanking}
              canBlock={canBlock}
              onBlockSite={(u, s) => void handleBlockSite(u, s)}
              onBlockUser={(u) => void handleBlockUser(u)}
            />
          )}
        </ChartCard>

        <BandwidthAreaChart data={bandwidth} days={days} loading={loading} />
        <UsersTreemapChart data={usersSites} loading={loading} />
      </div>
    </div>
  );
}

export default function AnalyticsPage() {
  return (
    <RouteGuard permission="analytics:view">
      <AnalyticsPageContent />
    </RouteGuard>
  );
}
