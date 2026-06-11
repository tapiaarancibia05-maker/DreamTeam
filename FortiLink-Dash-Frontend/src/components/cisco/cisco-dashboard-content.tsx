'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import {
  Server,
  RefreshCw,
  Search,
  Power,
  PowerOff,
  Lock,
  Home,
  AlertCircle,
  Building2,
} from 'lucide-react';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';
import type { CiscoDeviceInfo, CiscoInterface, CiscoLanClient } from '@/lib/cisco/types';
import { apiFetch } from '@/lib/auth/api';
import { useAuth } from '@/contexts/auth-context';
import { toast } from '@/hooks/use-toast';

type ApiErrorLike = { error?: string };

async function readJsonSafe<T>(res: Response): Promise<T | null> {
  const text = await res.text();
  if (!text) return null;
  try {
    return JSON.parse(text) as T;
  } catch {
    return null;
  }
}

function buildApiError(res: Response, body: ApiErrorLike | null): Error {
  const msg = body?.error || `Error HTTP ${res.status}`;
  return new Error(msg);
}

export default function CiscoDashboardContent() {
  const { hasPermission } = useAuth();
  const canAct = hasPermission('cisco:action') || hasPermission('dashboard:action');
  const [online, setOnline] = useState(false);
  const [loading, setLoading] = useState(true);
  const [interfaces, setInterfaces] = useState<CiscoInterface[]>([]);
  const [lanClients, setLanClients] = useState<CiscoLanClient[]>([]);
  const [device, setDevice] = useState<CiscoDeviceInfo | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [clientSearchTerm, setClientSearchTerm] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await apiFetch('/api/cisco/interfaces', { cache: 'no-store' });
      const body = await readJsonSafe<
        { interfaces: CiscoInterface[]; lanClients?: CiscoLanClient[]; device: CiscoDeviceInfo } & ApiErrorLike
      >(res);
      if (!res.ok) throw buildApiError(res, body);
      setInterfaces(body?.interfaces ?? []);
      setLanClients(body?.lanClients ?? []);
      setDevice(body?.device ?? null);
      setOnline(true);
    } catch (e) {
      setOnline(false);
      setInterfaces([]);
      setLanClients([]);
      setDevice(null);
      setErrorMsg(e instanceof Error ? e.message : 'Error al conectar con el switch');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const togglePort = async (port: string, current: 'up' | 'down') => {
    const next = current === 'up' ? 'down' : 'up';
    try {
      const res = await apiFetch(`/api/cisco/interfaces/${encodeURIComponent(port)}`, {
        method: 'PUT',
        body: JSON.stringify({ status: next }),
      });
      const body = await readJsonSafe<ApiErrorLike>(res);
      if (!res.ok) throw buildApiError(res, body);
      toast({ title: `Puerto ${port}`, description: next === 'up' ? 'Activado' : 'Apagado (shutdown)' });
      await load();
    } catch (e) {
      toast({
        title: 'No se pudo cambiar el puerto',
        description: e instanceof Error ? e.message : '',
        variant: 'destructive',
      });
    }
  };

  const filteredClients = lanClients.filter((client) => {
    const q = clientSearchTerm.trim().toLowerCase();
    if (!q) return true;
    return (
      client.port.toLowerCase().includes(q) ||
      client.device.toLowerCase().includes(q) ||
      client.mac.toLowerCase().includes(q) ||
      client.ip.toLowerCase().includes(q) ||
      client.capacity.toLowerCase().includes(q) ||
      client.osVersion.toLowerCase().includes(q) ||
      client.status.toLowerCase().includes(q)
    );
  });

  const filtered = interfaces.filter((iface) => {
    const q = searchTerm.trim().toLowerCase();
    if (!q) return true;
    const speed = iface.speedLabel || iface.speed;
    return (
      iface.name.toLowerCase().includes(q) ||
      iface.description.toLowerCase().includes(q) ||
      speed.toLowerCase().includes(q) ||
      String(iface.vlan).includes(q)
    );
  });

  return (
    <div className="flex flex-col gap-6 p-6 md:p-8">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex gap-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-500/15 text-emerald-600">
            <Server className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-tight md:text-3xl">Cisco Catalyst — lan5</h1>
            <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
              Misma vista operativa que FortiGate: estado de puertos físicos y acciones administrativas vía Telnet.
            </p>
            {device && (
              <p className="mt-2 text-xs text-muted-foreground font-mono">
                {device.hostname} · {device.model} · IOS {device.iosVersion}
                {device.managementIp ? ` · ${device.managementIp}` : ''}
              </p>
            )}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" size="sm" asChild className="gap-2">
            <Link href="/dashboard/datacenter">
              <Building2 className="h-4 w-4" />
              Data Center
            </Link>
          </Button>
          <Button variant="secondary" size="sm" asChild className="gap-2">
            <Link href="/dashboard">
              <Home className="h-4 w-4" />
              FortiGate
            </Link>
          </Button>
          <Button variant="secondary" size="sm" onClick={() => void load()} disabled={loading} className="gap-2">
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            Actualizar
          </Button>
        </div>
      </header>

      {!online && errorMsg && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Switch no alcanzable desde el backend</AlertTitle>
          <AlertDescription>
            {errorMsg}. El acceso debe ser <strong>EC2 → SSH FortiGate → Telnet Cisco</strong> (
            <code className="text-xs">CISCO_TRANSPORT=forti_ssh</code>). Si la API Forti responde pero SSH falla,
            configure en el <strong>router/CPE</strong> el reenvío del puerto 22 (o 2222) hacia el Forti y permita la IP{' '}
            <code className="text-xs">34.231.132.86</code>. Ver <code className="text-xs">docs/CISCO_AWS_FORTI_JUMP.md</code>.
          </AlertDescription>
        </Alert>
      )}

      <Card className="border-border bg-card/50 backdrop-blur-sm">
        <CardHeader className="flex flex-row items-center justify-between pb-2 space-y-0">
          <div>
            <CardTitle className="text-lg font-semibold">Estado de interfaces</CardTitle>
            <CardDescription>
              Datos en vivo del switch: estado, VLAN, velocidad negociada y tipo de dispositivo (MAC + Forti lan5)
            </CardDescription>
          </div>
          <div className="relative w-full max-w-[240px]">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Buscar puerto..."
              className="pl-9 bg-background/50"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-muted-foreground border-b border-border">
                <tr>
                  <th className="text-left py-3 px-4 font-medium">Puerto</th>
                  <th className="text-left py-3 px-4 font-medium">Estado</th>
                  <th className="text-left py-3 px-4 font-medium">Descripción</th>
                  <th className="text-left py-3 px-4 font-medium">VLAN</th>
                  <th className="text-left py-3 px-4 font-medium">Velocidad</th>
                  {canAct && <th className="text-right py-3 px-4 font-medium">Acción</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {loading && (
                  <tr>
                    <td colSpan={canAct ? 6 : 5} className="py-8 text-center text-muted-foreground">
                      Consultando switch…
                    </td>
                  </tr>
                )}
                {!loading && filtered.length === 0 && (
                  <tr>
                    <td colSpan={canAct ? 6 : 5} className="py-8 text-center text-muted-foreground">
                      {online ? 'Sin puertos que coincidan.' : 'Sin datos del switch.'}
                    </td>
                  </tr>
                )}
                {filtered.map((iface) => (
                  <tr key={iface.name} className="hover:bg-primary/5">
                    <td className="py-4 px-4 font-semibold font-mono">{iface.name}</td>
                    <td className="py-4 px-4">
                      <div className="flex items-center gap-2">
                        <div
                          className={`w-2 h-2 rounded-full ${
                            iface.status === 'up' ? 'bg-emerald-500' : 'bg-destructive'
                          }`}
                        />
                        <span className={iface.status === 'up' ? 'text-emerald-600' : 'text-destructive'}>
                          {iface.statusLabel ?? (iface.status === 'up' ? 'Conectado' : 'Desconectado')}
                        </span>
                      </div>
                    </td>
                    <td className="py-4 px-4 text-muted-foreground">
                      <span>{iface.connectedDeviceType ?? iface.description}</span>
                      {iface.connectedIp && (
                        <span className="block text-xs font-mono text-muted-foreground/80">{iface.connectedIp}</span>
                      )}
                    </td>
                    <td className="py-4 px-4">
                      <Badge variant="outline">{iface.vlan}</Badge>
                    </td>
                    <td className="py-4 px-4 text-muted-foreground font-mono text-xs">
                      {iface.speedLabel ?? (iface.status === 'down' ? '—' : iface.speed)}
                    </td>
                    {canAct && (
                      <td className="py-4 px-4 text-right">
                        {iface.protected && iface.status === 'up' ? (
                          <TooltipProvider>
                            <Tooltip>
                              <TooltipTrigger asChild>
                                <span className="inline-flex">
                                  <Button variant="ghost" size="icon" disabled className="h-8 w-8 opacity-60">
                                    <Lock className="h-4 w-4" />
                                  </Button>
                                </span>
                              </TooltipTrigger>
                              <TooltipContent>{iface.protectedReason || 'Puerto protegido'}</TooltipContent>
                            </Tooltip>
                          </TooltipProvider>
                        ) : (
                          <Button
                            variant="ghost"
                            size="icon"
                            className={`h-8 w-8 ${
                              iface.status === 'up'
                                ? 'text-destructive hover:bg-destructive/10'
                                : 'text-emerald-600 hover:bg-emerald-500/10'
                            }`}
                            onClick={() => void togglePort(iface.name, iface.status)}
                          >
                            {iface.status === 'up' ? (
                              <PowerOff className="h-4 w-4" />
                            ) : (
                              <Power className="h-4 w-4" />
                            )}
                          </Button>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      <Card className="border-border bg-card/50 backdrop-blur-sm">
        <CardHeader className="flex flex-row items-center justify-between pb-2 space-y-0">
          <div>
            <CardTitle className="text-lg font-semibold">Detalle de clientes LAN</CardTitle>
            <CardDescription>
              Endpoints cableados al switch (Fa0/x) y uplink Forti (Gi0/1). En FortiGate solo aparece el switch en lan5
            </CardDescription>
          </div>
          <div className="relative w-full max-w-[240px]">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Buscar cliente..."
              className="pl-9 bg-background/50"
              value={clientSearchTerm}
              onChange={(e) => setClientSearchTerm(e.target.value)}
            />
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="py-8 text-center text-sm text-muted-foreground">Consultando clientes…</p>
          ) : filteredClients.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              {online
                ? 'No hay puertos conectados con dispositivo detectado, o no coinciden con la búsqueda.'
                : 'Sin datos de clientes LAN.'}
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-muted-foreground border-b border-border">
                  <tr>
                    <th className="text-left py-3 px-4 font-medium">Puerto</th>
                    <th className="text-left py-3 px-4 font-medium">Dispositivo</th>
                    <th className="text-left py-3 px-4 font-medium">MAC</th>
                    <th className="text-left py-3 px-4 font-medium">Capacidad</th>
                    <th className="text-left py-3 px-4 font-medium">IP</th>
                    <th className="text-left py-3 px-4 font-medium">Versión S.O.</th>
                    <th className="text-left py-3 px-4 font-medium">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {filteredClients.map((client, idx) => (
                    <tr
                      key={`${client.port}-${client.mac}-${idx}`}
                      className="hover:bg-primary/5 transition-colors"
                    >
                      <td className="py-3 px-4">
                        <Badge variant="outline" className="font-mono text-[10px]">
                          {client.port}
                        </Badge>
                      </td>
                      <td className="py-3 px-4 font-medium">{client.device}</td>
                      <td className="py-3 px-4 font-mono text-xs text-muted-foreground">{client.mac}</td>
                      <td className="py-3 px-4 text-muted-foreground">{client.capacity}</td>
                      <td className="py-3 px-4 font-mono text-xs">{client.ip}</td>
                      <td className="py-3 px-4 text-xs text-muted-foreground">{client.osVersion}</td>
                      <td className="py-3 px-4">
                        <Badge
                          variant={
                            client.status === 'Online' || client.status === 'Conectado'
                              ? 'default'
                              : 'secondary'
                          }
                          className="text-[10px]"
                        >
                          {client.status}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
