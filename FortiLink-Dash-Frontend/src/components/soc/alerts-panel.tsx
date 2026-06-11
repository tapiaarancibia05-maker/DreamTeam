'use client';

import { useCallback, useEffect, useState } from 'react';
import { RefreshCw, CheckCircle2, ShieldAlert, Ban } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { useAuth } from '@/contexts/auth-context';
import { toast } from '@/hooks/use-toast';
import {
  ackAlert,
  enforceAlert,
  evaluateAlerts,
  fetchAlerts,
  fetchAlertsSummary,
  resolveAlert,
  type SecurityAlert,
} from '@/lib/soc/api';

const SEVERITY_CLASS: Record<string, string> = {
  low: 'bg-slate-500/15 text-slate-600',
  medium: 'bg-amber-500/15 text-amber-700',
  high: 'bg-orange-500/15 text-orange-700',
  critical: 'bg-red-500/15 text-red-700',
};

function severityBadge(severity: string) {
  const cls = SEVERITY_CLASS[severity] ?? SEVERITY_CLASS.medium;
  return (
    <Badge variant="outline" className={cls}>
      {severity}
    </Badge>
  );
}

export function AlertsPanel() {
  const { hasPermission } = useAuth();
  const canAct = hasPermission('soc:action');
  const [items, setItems] = useState<SecurityAlert[]>([]);
  const [summary, setSummary] = useState({ open: 0, openHigh: 0 });
  const [statusFilter, setStatusFilter] = useState<string>('open');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [list, sum] = await Promise.all([
        fetchAlerts(statusFilter === 'all' ? undefined : (statusFilter as 'open' | 'acked' | 'resolved')),
        fetchAlertsSummary(),
      ]);
      setItems(list.items);
      setSummary({ open: sum.open, openHigh: sum.openHigh });
    } catch (e) {
      toast({
        title: 'Error al cargar alertas',
        description: e instanceof Error ? e.message : 'Error desconocido',
        variant: 'destructive',
      });
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const runEvaluate = async () => {
    if (!canAct) return;
    setBusy(true);
    try {
      const res = await evaluateAlerts();
      toast({
        title: 'Evaluación completada',
        description: `${res.created} alerta(s) nueva(s)`,
      });
      await load();
    } catch (e) {
      toast({
        title: 'Error en evaluación',
        description: e instanceof Error ? e.message : 'Error',
        variant: 'destructive',
      });
    } finally {
      setBusy(false);
    }
  };

  const onAck = async (id: number) => {
    setBusy(true);
    try {
      await ackAlert(id);
      await load();
    } catch (e) {
      toast({ title: 'Error', description: String(e), variant: 'destructive' });
    } finally {
      setBusy(false);
    }
  };

  const onResolve = async (id: number) => {
    setBusy(true);
    try {
      await resolveAlert(id);
      await load();
    } catch (e) {
      toast({ title: 'Error', description: String(e), variant: 'destructive' });
    } finally {
      setBusy(false);
    }
  };

  const onEnforce = async (id: number) => {
    setBusy(true);
    try {
      await enforceAlert(id);
      toast({ title: 'Bloqueo aplicado', description: `Alerta #${id}` });
      await load();
    } catch (e) {
      toast({ title: 'No se pudo bloquear', description: String(e), variant: 'destructive' });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-4">
          <div>
            <CardTitle className="flex items-center gap-2">
              <ShieldAlert className="h-5 w-5 text-primary" />
              Alertas de seguridad
            </CardTitle>
            <CardDescription>
              Violaciones detectadas automáticamente (tráfico anómalo, regresión baseline). Reglas V2 y V5.
            </CardDescription>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              className="h-9 rounded-md border border-input bg-background px-3 text-sm"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="open">Abiertas</option>
              <option value="acked">Reconocidas</option>
              <option value="resolved">Resueltas</option>
              <option value="all">Todas</option>
            </select>
            <Button variant="outline" size="sm" onClick={() => void load()} disabled={loading || busy}>
              <RefreshCw className={`mr-2 h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
              Actualizar
            </Button>
            {canAct && (
              <Button size="sm" onClick={() => void runEvaluate()} disabled={busy}>
                Evaluar reglas
              </Button>
            )}
          </div>
        </CardHeader>
        <CardContent>
          <div className="mb-4 flex gap-4 text-sm text-muted-foreground">
            <span>
              Abiertas: <strong className="text-foreground">{summary.open}</strong>
            </span>
            <span>
              Alta/crítica: <strong className="text-foreground">{summary.openHigh}</strong>
            </span>
          </div>
          {loading ? (
            <div className="space-y-3">
              <Skeleton className="h-16 w-full" />
              <Skeleton className="h-16 w-full" />
            </div>
          ) : items.length === 0 ? (
            <p className="text-sm text-muted-foreground">No hay alertas para el filtro seleccionado.</p>
          ) : (
            <div className="space-y-3">
              {items.map((a) => (
                <div
                  key={a.id}
                  className="flex flex-col gap-3 rounded-xl border border-border/60 p-4 md:flex-row md:items-center md:justify-between"
                >
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs text-muted-foreground">#{a.id}</span>
                      <Badge variant="secondary">{a.ruleId}</Badge>
                      {severityBadge(a.severity)}
                      <Badge variant="outline">{a.status}</Badge>
                    </div>
                    <p className="text-sm font-medium">{a.message}</p>
                    <p className="text-xs text-muted-foreground">
                      {[a.userLabel, a.srcIp, a.target].filter(Boolean).join(' · ')}
                      {a.createdAt ? ` · ${new Date(a.createdAt).toLocaleString()}` : ''}
                    </p>
                  </div>
                  {canAct && a.status === 'open' && (
                    <div className="flex flex-wrap gap-2">
                      <Button size="sm" variant="outline" onClick={() => void onAck(a.id)} disabled={busy}>
                        <CheckCircle2 className="mr-1 h-4 w-4" />
                        Reconocer
                      </Button>
                      {(a.ruleId === 'V2' || a.srcIp) && (
                        <Button size="sm" variant="destructive" onClick={() => void onEnforce(a.id)} disabled={busy}>
                          <Ban className="mr-1 h-4 w-4" />
                          Bloquear
                        </Button>
                      )}
                      <Button size="sm" variant="ghost" onClick={() => void onResolve(a.id)} disabled={busy}>
                        Resolver
                      </Button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
