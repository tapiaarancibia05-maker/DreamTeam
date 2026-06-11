'use client';

import { useCallback, useEffect, useState } from 'react';
import { RefreshCw, Plus, Trash2, AlertTriangle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Skeleton } from '@/components/ui/skeleton';
import { useAuth } from '@/contexts/auth-context';
import { toast } from '@/hooks/use-toast';
import {
  blockIp,
  blockMac,
  blockUrl,
  fetchBlockAudit,
  fetchBlockedIps,
  fetchBlockedMacs,
  fetchBlockedUrls,
  unblockIp,
  unblockMac,
  unblockUrl,
  type BlockAuditEntry,
} from '@/lib/soc/api';
import type { BlockedIpEntry, BlockedMacEntry, BlockedUrlEntry } from '@/lib/soc/types';

const IPV4_RE = /^\d{1,3}(\.\d{1,3}){3}$/;
const MAC_RE = /^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$/;

export function BlocksPanel() {
  const { hasPermission } = useAuth();
  const canAct = hasPermission('soc:action') || hasPermission('dashboard:action');

  const [ips, setIps] = useState<BlockedIpEntry[]>([]);
  const [macs, setMacs] = useState<BlockedMacEntry[]>([]);
  const [urls, setUrls] = useState<BlockedUrlEntry[]>([]);
  const [baselineRequired, setBaselineRequired] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [ipDialog, setIpDialog] = useState(false);
  const [urlDialog, setUrlDialog] = useState(false);
  const [newIp, setNewIp] = useState('');
  const [ipComment, setIpComment] = useState('');
  const [newUrl, setNewUrl] = useState('');
  const [macDialog, setMacDialog] = useState(false);
  const [newMac, setNewMac] = useState('');
  const [macComment, setMacComment] = useState('');
  const [audit, setAudit] = useState<BlockAuditEntry[]>([]);
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ipData, macData, urlData, auditData] = await Promise.all([
        fetchBlockedIps(),
        fetchBlockedMacs().catch(() => ({ items: [], macs: [], count: 0, baseline_required: false })),
        fetchBlockedUrls(),
        fetchBlockAudit('active').catch(() => ({ items: [], count: 0 })),
      ]);
      setIps(ipData.items);
      setMacs(macData.items);
      setBaselineRequired(Boolean(ipData.baseline_required || macData.baseline_required));
      setUrls(urlData.urls);
      setAudit(auditData.items);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Error al cargar bloqueos');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleBlockIp = async () => {
    const ip = newIp.trim();
    if (!IPV4_RE.test(ip)) {
      toast({ title: 'IPv4 inválida', variant: 'destructive' });
      return;
    }
    setSubmitting(true);
    try {
      const res = await blockIp(ip, ipComment.trim());
      toast({ title: 'IP bloqueada', description: res.message });
      setIpDialog(false);
      setNewIp('');
      setIpComment('');
      await load();
    } catch (e) {
      toast({
        title: 'No se pudo bloquear',
        description: e instanceof Error ? e.message : '',
        variant: 'destructive',
      });
    } finally {
      setSubmitting(false);
    }
  };

  const handleUnblockIp = async (ip: string) => {
    if (ip.toUpperCase().startsWith('MAC-')) {
      await handleUnblockMac(ip);
      return;
    }
    if (!confirm(`¿Desbloquear ${ip}?`)) return;
    try {
      const res = await unblockIp(ip);
      toast({ title: 'IP desbloqueada', description: res.message });
      await load();
    } catch (e) {
      toast({
        title: 'Error',
        description: e instanceof Error ? e.message : '',
        variant: 'destructive',
      });
    }
  };

  const handleBlockUrl = async () => {
    const url = newUrl.trim();
    if (!url) {
      toast({ title: 'URL requerida', variant: 'destructive' });
      return;
    }
    setSubmitting(true);
    try {
      const res = await blockUrl(url);
      toast({ title: 'URL bloqueada', description: res.message });
      setUrlDialog(false);
      setNewUrl('');
      await load();
    } catch (e) {
      toast({
        title: 'No se pudo bloquear URL',
        description: e instanceof Error ? e.message : '',
        variant: 'destructive',
      });
    } finally {
      setSubmitting(false);
    }
  };

  const handleUnblockMac = async (mac: string) => {
    if (!confirm(`¿Desbloquear ${mac}?`)) return;
    try {
      const res = await unblockMac(mac);
      toast({ title: 'MAC desbloqueada', description: res.message });
      await load();
    } catch (e) {
      toast({
        title: 'Error',
        description: e instanceof Error ? e.message : '',
        variant: 'destructive',
      });
    }
  };

  const handleBlockMac = async () => {
    const mac = newMac.trim();
    if (!MAC_RE.test(mac)) {
      toast({ title: 'MAC inválida', variant: 'destructive' });
      return;
    }
    setSubmitting(true);
    try {
      const res = await blockMac(mac, macComment.trim());
      toast({ title: 'MAC bloqueada', description: res.message });
      setMacDialog(false);
      setNewMac('');
      setMacComment('');
      await load();
    } catch (e) {
      toast({
        title: 'No se pudo bloquear MAC',
        description: e instanceof Error ? e.message : '',
        variant: 'destructive',
      });
    } finally {
      setSubmitting(false);
    }
  };

  const handleUnblockUrl = async (url: string) => {
    if (!confirm(`¿Quitar ${url} del blocklist?`)) return;
    try {
      const res = await unblockUrl(url);
      toast({ title: 'URL eliminada', description: res.message });
      await load();
    } catch (e) {
      toast({
        title: 'Error',
        description: e instanceof Error ? e.message : '',
        variant: 'destructive',
      });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-muted-foreground max-w-xl">
          Bloqueos en FortiGate (grupo SOC_BLOCKLIST y filtro URL). Las políticas 98 (LAN/MAC) y 99
          (WAN/IP) descartan tráfico de equipos en el grupo.
        </p>
        <Button variant="secondary" size="sm" onClick={() => void load()} disabled={loading} className="gap-2">
          <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          Actualizar
        </Button>
      </div>

      {!canAct && (
        <Alert>
          <AlertTriangle className="h-4 w-4" />
          <AlertTitle>Solo lectura</AlertTitle>
          <AlertDescription>
            Tu rol puede ver listas pero no bloquear ni desbloquear (falta permiso soc:action).
          </AlertDescription>
        </Alert>
      )}

      {baselineRequired && (
        <Alert className="border-amber-500/40 bg-amber-500/10">
          <AlertTriangle className="h-4 w-4" />
          <AlertTitle>Baseline pendiente</AlertTitle>
          <AlertDescription>
            SOC_BLOCKLIST no existe en el Forti. Aplique las políticas FP0–FP4 desde el baseline en el servidor.
          </AlertDescription>
        </Alert>
      )}

      {error && (
        <Alert variant="destructive">
          <AlertTitle>Error</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      <Tabs defaultValue="ips">
        <TabsList>
          <TabsTrigger value="ips">IPs ({ips.length})</TabsTrigger>
          <TabsTrigger value="urls">URLs ({urls.length})</TabsTrigger>
          <TabsTrigger value="mac">MAC ({macs.length})</TabsTrigger>
          <TabsTrigger value="audit">Auditoría ({audit.length})</TabsTrigger>
        </TabsList>

        <TabsContent value="ips" className="mt-4 space-y-4">
          {canAct && (
            <Button size="sm" className="gap-2" onClick={() => setIpDialog(true)}>
              <Plus className="h-4 w-4" />
              Bloquear IP
            </Button>
          )}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">IPs en SOC_BLOCKLIST</CardTitle>
              <CardDescription>Direcciones bloqueadas dinámicamente</CardDescription>
            </CardHeader>
            <CardContent>
              {loading ? (
                <Skeleton className="h-24 w-full" />
              ) : ips.length === 0 ? (
                <p className="text-sm text-muted-foreground">No hay IPs bloqueadas.</p>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-border/60">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border/60 bg-muted/30 text-left text-xs text-muted-foreground">
                        <th className="px-4 py-2">IP</th>
                        <th className="px-4 py-2">Comentario</th>
                        {canAct && <th className="px-4 py-2 w-24" />}
                      </tr>
                    </thead>
                    <tbody>
                      {ips.map((row) => (
                        <tr key={row.ip} className="border-b border-border/40 last:border-0">
                          <td className="px-4 py-2 font-mono text-xs">{row.ip}</td>
                          <td className="px-4 py-2 text-muted-foreground max-w-md truncate">
                            {row.comment?.trim() || '—'}
                          </td>
                          {canAct && (
                            <td className="px-4 py-2">
                              <Button
                                variant="ghost"
                                size="sm"
                                className="text-destructive hover:text-destructive"
                                onClick={() => void handleUnblockIp(row.ip)}
                              >
                                <Trash2 className="h-4 w-4" />
                                Quitar
                              </Button>
                            </td>
                          )}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="urls" className="mt-4 space-y-4">
          {canAct && (
            <Button size="sm" className="gap-2" onClick={() => setUrlDialog(true)}>
              <Plus className="h-4 w-4" />
              Bloquear URL
            </Button>
          )}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">SOC_URL_BLOCKLIST</CardTitle>
              <CardDescription>Entradas del filtro web del baseline</CardDescription>
            </CardHeader>
            <CardContent>
              {loading ? (
                <Skeleton className="h-24 w-full" />
              ) : urls.length === 0 ? (
                <p className="text-sm text-muted-foreground">Sin entradas.</p>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-border/60">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border/60 bg-muted/30 text-left text-xs text-muted-foreground">
                        <th className="px-4 py-2">URL</th>
                        <th className="px-4 py-2">Tipo</th>
                        <th className="px-4 py-2">Acción</th>
                        {canAct && <th className="px-4 py-2 w-24" />}
                      </tr>
                    </thead>
                    <tbody>
                      {urls.map((row, i) => {
                        const u = row.url ?? '';
                        return (
                          <tr key={`${u}-${i}`} className="border-b border-border/40 last:border-0">
                            <td className="px-4 py-2 font-mono text-xs max-w-md truncate">{u}</td>
                            <td className="px-4 py-2">{row.type ?? '—'}</td>
                            <td className="px-4 py-2">{row.action ?? '—'}</td>
                            {canAct && (
                              <td className="px-4 py-2">
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  className="text-destructive"
                                  onClick={() => void handleUnblockUrl(u)}
                                >
                                  Quitar
                                </Button>
                              </td>
                            )}
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="mac" className="mt-4 space-y-4">
          {canAct && (
            <Button size="sm" className="gap-2" onClick={() => setMacDialog(true)}>
              <Plus className="h-4 w-4" />
              Bloquear MAC
            </Button>
          )}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">MAC en SOC_BLOCKLIST</CardTitle>
              <CardDescription>
                Address objects tipo MAC; en campus aplica la política 98 (requiere baseline FP4-LAN).
              </CardDescription>
            </CardHeader>
            <CardContent>
              {loading ? (
                <Skeleton className="h-24 w-full" />
              ) : macs.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No hay MAC bloqueadas. Use el formato aa:bb:cc:dd:ee:ff.
                </p>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-border/60">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border/60 bg-muted/30 text-left text-xs text-muted-foreground">
                        <th className="px-4 py-2">MAC</th>
                        <th className="px-4 py-2">Comentario</th>
                        {canAct && <th className="px-4 py-2 w-24" />}
                      </tr>
                    </thead>
                    <tbody>
                      {macs.map((row) => (
                        <tr key={row.mac} className="border-b border-border/40 last:border-0">
                          <td className="px-4 py-2 font-mono text-xs">{row.mac}</td>
                          <td className="px-4 py-2 text-muted-foreground max-w-md truncate">
                            {row.comment?.trim() || '—'}
                          </td>
                          {canAct && (
                            <td className="px-4 py-2">
                              <Button
                                variant="ghost"
                                size="sm"
                                className="text-destructive hover:text-destructive"
                                onClick={() => void handleUnblockMac(row.mac)}
                              >
                                <Trash2 className="h-4 w-4" />
                                Quitar
                              </Button>
                            </td>
                          )}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="audit" className="mt-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Registro en base de datos</CardTitle>
              <CardDescription>Bloqueos activos (IP, MAC, URL, usuario cautivo)</CardDescription>
            </CardHeader>
            <CardContent>
              {loading ? (
                <Skeleton className="h-24 w-full" />
              ) : audit.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  Sin registros activos. Ejecute migrate_blocked_devices.py en RDS si la tabla no existe.
                </p>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-border/60">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border/60 bg-muted/30 text-left text-xs text-muted-foreground">
                        <th className="px-3 py-2">Tipo</th>
                        <th className="px-3 py-2">Objetivo</th>
                        <th className="px-3 py-2">Origen</th>
                        <th className="px-3 py-2">Por</th>
                        <th className="px-3 py-2">Fecha</th>
                      </tr>
                    </thead>
                    <tbody>
                      {audit.map((row) => (
                        <tr key={row.id} className="border-b border-border/40 last:border-0">
                          <td className="px-3 py-2">{row.blockType}</td>
                          <td className="px-3 py-2 font-mono text-xs max-w-xs truncate">{row.target}</td>
                          <td className="px-3 py-2">{row.source}</td>
                          <td className="px-3 py-2">{row.blockedBy ?? '—'}</td>
                          <td className="px-3 py-2 text-xs text-muted-foreground">
                            {row.createdAt?.slice(0, 16).replace('T', ' ') ?? '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      <Dialog open={ipDialog} onOpenChange={setIpDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Bloquear IP</DialogTitle>
            <DialogDescription>Se agregará al grupo SOC_BLOCKLIST (política 99 en WAN).</DialogDescription>
          </DialogHeader>
          <div className="space-y-3 py-2">
            <Input
              placeholder="203.0.113.99"
              value={newIp}
              onChange={(e) => setNewIp(e.target.value)}
            />
            <Input
              placeholder="Comentario (opcional)"
              value={ipComment}
              onChange={(e) => setIpComment(e.target.value)}
            />
          </div>
          <DialogFooter>
            <Button variant="secondary" onClick={() => setIpDialog(false)}>
              Cancelar
            </Button>
            <Button disabled={submitting} onClick={() => void handleBlockIp()}>
              Bloquear
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={urlDialog} onOpenChange={setUrlDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Bloquear URL</DialogTitle>
            <DialogDescription>Dominio o patrón simple en SOC_URL_BLOCKLIST.</DialogDescription>
          </DialogHeader>
          <Input
            placeholder="ejemplo-malicioso.com"
            value={newUrl}
            onChange={(e) => setNewUrl(e.target.value)}
            className="my-2"
          />
          <DialogFooter>
            <Button variant="secondary" onClick={() => setUrlDialog(false)}>
              Cancelar
            </Button>
            <Button disabled={submitting} onClick={() => void handleBlockUrl()}>
              Bloquear
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={macDialog} onOpenChange={setMacDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Bloquear MAC</DialogTitle>
            <DialogDescription>
              Se agregará al grupo SOC_BLOCKLIST. En campus aplica la política 98 (LAN); la 99 es tráfico entrante WAN.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-3 py-2">
            <Input
              placeholder="aa:bb:cc:dd:ee:ff"
              value={newMac}
              onChange={(e) => setNewMac(e.target.value)}
            />
            <Input
              placeholder="Comentario (opcional)"
              value={macComment}
              onChange={(e) => setMacComment(e.target.value)}
            />
          </div>
          <DialogFooter>
            <Button variant="secondary" onClick={() => setMacDialog(false)}>
              Cancelar
            </Button>
            <Button disabled={submitting} onClick={() => void handleBlockMac()}>
              Bloquear
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
