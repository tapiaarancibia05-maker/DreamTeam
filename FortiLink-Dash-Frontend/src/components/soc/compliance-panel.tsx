'use client';

import { useCallback, useEffect, useState } from 'react';
import { RefreshCw, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Skeleton } from '@/components/ui/skeleton';
import { fetchCompliance } from '@/lib/soc/api';
import type { ComplianceCategory, SocComplianceReport } from '@/lib/soc/types';

const CATEGORY_LABELS: Record<string, string> = {
  hardening: 'Hardening',
  logging: 'Logging',
  threat_feeds: 'Threat feeds',
  firewall_policies: 'Firewall SOC',
  port_blocking: 'Puertos',
  web_blocking: 'Filtrado web',
};

const NORMATIVE_LABELS: Record<string, string> = {
  ley_21663_chile: 'Ley 21.663',
  cis_benchmark: 'CIS',
  nist_800_41: 'NIST 800-41',
  iso_27001_2022: 'ISO 27001',
};

function pctColor(pct: number): string {
  if (pct >= 100) return 'bg-emerald-500';
  if (pct >= 80) return 'bg-amber-500';
  return 'bg-red-500';
}

function CategoryBar({ id, cat }: { id: string; cat: ComplianceCategory }) {
  if (cat.total === 0) return null;
  const label = CATEGORY_LABELS[id] ?? id;
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-sm">
        <span className="font-medium">{label}</span>
        <span className="tabular-nums text-muted-foreground">
          {cat.pct}% ({cat.applied}/{cat.total})
        </span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-muted/60">
        <div
          className={`h-full rounded-full transition-all ${pctColor(cat.pct)}`}
          style={{ width: `${Math.min(100, cat.pct)}%` }}
        />
      </div>
      {cat.missing?.length > 0 && (
        <p className="text-xs text-amber-600 dark:text-amber-400">
          Pendiente: {cat.missing.join(', ')}
        </p>
      )}
    </div>
  );
}

export function CompliancePanel() {
  const [report, setReport] = useState<SocComplianceReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setReport(await fetchCompliance());
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Error al cargar compliance');
      setReport(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const overall = report?.overall_pct ?? 0;
  const alerts = report?.alerts ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-end gap-2">
        <Button variant="secondary" size="sm" onClick={() => void load()} disabled={loading} className="gap-2">
          <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          Actualizar
        </Button>
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertTriangle className="h-4 w-4" />
          <AlertTitle>Error</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {loading && !report ? (
        <div className="grid gap-4 md:grid-cols-2">
          <Skeleton className="h-40 rounded-2xl" />
          <Skeleton className="h-40 rounded-2xl" />
          <Skeleton className="h-64 rounded-2xl md:col-span-2" />
        </div>
      ) : report ? (
        <>
          {alerts.length > 0 && (
            <Alert className="border-amber-500/40 bg-amber-500/10">
              <AlertTriangle className="h-4 w-4 text-amber-600" />
              <AlertTitle>Alertas SOC</AlertTitle>
              <AlertDescription>
                <ul className="mt-1 list-inside list-disc text-sm">
                  {alerts.map((a) => (
                    <li key={a}>{a}</li>
                  ))}
                </ul>
              </AlertDescription>
            </Alert>
          )}

          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            <Card className="border-primary/20 bg-primary/5 md:col-span-1">
              <CardHeader className="pb-2">
                <CardTitle className="text-lg">Cumplimiento global</CardTitle>
                <CardDescription>Baseline FortiLink v3</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex items-end gap-2">
                  <span className="text-5xl font-bold tabular-nums tracking-tight">{overall}%</span>
                  {overall >= 100 ? (
                    <CheckCircle2 className="mb-2 h-8 w-8 text-emerald-500" />
                  ) : null}
                </div>
                <p className="mt-2 text-xs text-muted-foreground">
                  Actualizado: {new Date(report.timestamp).toLocaleString('es-CL')}
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">FortiGate</CardTitle>
              </CardHeader>
              <CardContent className="space-y-1 text-sm">
                <p>
                  <span className="text-muted-foreground">Host:</span>{' '}
                  {report.fortigate?.host ?? '—'}
                </p>
                <p>
                  <span className="text-muted-foreground">Modelo:</span>{' '}
                  {report.fortigate?.model ?? '—'} · {report.fortigate?.firmware ?? '—'}
                </p>
                <p>
                  <span className="text-muted-foreground">API:</span> {report.fortilink?.api_user ?? '—'}
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Visibilidad</CardTitle>
              </CardHeader>
              <CardContent className="space-y-1 text-sm">
                <p>
                  Syslog:{' '}
                  <span className="font-mono text-xs">
                    {report.fortilink?.syslog_host}:{report.fortilink?.syslog_port ?? 514}
                  </span>
                </p>
                <p>
                  Blocklist IPs:{' '}
                  {report.soc_objects?.SOC_BLOCKLIST?.exists ? (
                    <Badge variant="outline">{report.soc_objects.SOC_BLOCKLIST.member_count} entradas</Badge>
                  ) : (
                    <Badge variant="destructive">No configurada</Badge>
                  )}
                </p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Por categoría</CardTitle>
              <CardDescription>Políticas del baseline aplicadas en el FortiGate</CardDescription>
            </CardHeader>
            <CardContent className="grid gap-5 sm:grid-cols-2">
              {Object.entries(report.compliance).map(([id, cat]) => (
                <CategoryBar key={id} id={id} cat={cat} />
              ))}
            </CardContent>
          </Card>

          {report.normative && (
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Marcos normativos</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-wrap gap-3">
                {Object.entries(report.normative).map(([key, n]) => (
                  <div
                    key={key}
                    className={`rounded-xl border px-4 py-3 ${
                      n.compliant ? 'border-emerald-500/30 bg-emerald-500/10' : 'border-border/60'
                    }`}
                  >
                    <div className="text-xs text-muted-foreground">{NORMATIVE_LABELS[key] ?? key}</div>
                    <div className="text-2xl font-bold tabular-nums">{n.score}%</div>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </>
      ) : null}
    </div>
  );
}
