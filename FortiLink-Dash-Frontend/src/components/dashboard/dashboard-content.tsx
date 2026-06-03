"use client";

import { useCallback, useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { Card, CardHeader, CardTitle, CardContent, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { Input } from '@/components/ui/input';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { 
  Dialog, 
  DialogContent, 
  DialogHeader, 
  DialogTitle, 
  DialogDescription, 
  DialogFooter,
  DialogClose
} from '@/components/ui/dialog';
import { 
  Shield, 
  RefreshCw, 
  Server, 
  Search, 
  Terminal, 
  Zap, 
  Power, 
  PowerOff,
  Lock,
  Settings,
  Cpu,
  Save,
  RotateCcw,
  Info,
  Home,
  AlertCircle,
  Download,
} from 'lucide-react';
import { 
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import type { FortiDeviceInfo, FortiInterface } from '@/lib/fortigate/types';
import { apiFetch } from '@/lib/auth/api';
import { resolveApiUrl } from '@/lib/auth/api-base';
import { useAuth } from '@/contexts/auth-context';
import { toast } from '@/hooks/use-toast';

const OFFLINE_CONFIG_TEXT = [
  '# FortiGate fuera de linea',
  '# No se pudo consultar la configuracion activa.',
  '# Verifique host, API key, red y permisos del API user.',
].join('\n');

const EXPIRED_CONFIG_TEXT = [
  '# Configuracion ocultada por seguridad',
  '# La vista de configuracion expiro despues de 30 segundos.',
  '# Presione "Actualizar" para volver a mostrarla temporalmente.',
].join('\n');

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
  return new Error(body?.error || `HTTP ${res.status}`);
}

export default function DashboardContent() {
  const { hasPermission } = useAuth();
  const canInterfaceAction = hasPermission('dashboard:action');
  const canViewConfig = hasPermission('fortigate:config');
  const canAdminActions = hasPermission('fortigate:admin_actions');
  const [isClientMounted, setIsClientMounted] = useState(false);
  const [fortiOnline, setFortiOnline] = useState(false);
  const [bootstrapping, setBootstrapping] = useState(true);
  const [interfaces, setInterfaces] = useState<FortiInterface[]>([]);
  const [device, setDevice] = useState<FortiDeviceInfo | null>(null);
  const [configText, setConfigText] = useState(OFFLINE_CONFIG_TEXT);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [isConfigRefreshing, setIsConfigRefreshing] = useState(false);
  const [configExpiresAt, setConfigExpiresAt] = useState<number | null>(null);
  const [configSecondsLeft, setConfigSecondsLeft] = useState(0);
  const [searchTerm, setSearchTerm] = useState('');
  const [activeTab, setActiveTab] = useState('interfaces');
  const [isManageDialogOpen, setIsManageDialogOpen] = useState(false);
  const lanClientsSignatureRef = useRef('');

  const refreshInterfaces = useCallback(async () => {
    const res = await apiFetch('/api/fortigate/interfaces', { cache: 'no-store' });
    const body = await readJsonSafe<{ interfaces: FortiInterface[] } & ApiErrorLike>(res);
    if (!res.ok) {
      throw buildApiError(res, body);
    }
    if (!body?.interfaces) {
      throw new Error('Respuesta no valida del servidor.');
    }
    const data = body as { interfaces: FortiInterface[] };
    setInterfaces(data.interfaces);
    return data.interfaces;
  }, []);

  const getLanClientsSignature = useCallback((rows: FortiInterface[]) => {
    const lan = rows.find((r) => (r.name || '').toLowerCase() === 'lan');
    const details = lan?.connectedClientDetails ?? [];
    return details
      .map((d) => `${(d.ip || '').trim().toLowerCase()}|${(d.mac || '').trim().toLowerCase()}|${(d.hostname || '').trim().toLowerCase()}`)
      .sort()
      .join('||');
  }, []);

  const refreshConfig = useCallback(async () => {
    const sessionRes = await apiFetch('/api/fortigate/config/session', {
      method: 'POST',
      cache: 'no-store',
    });
    const sessionBody = await readJsonSafe<{ sessionToken?: string } & ApiErrorLike>(sessionRes);
    if (!sessionRes.ok || !sessionBody?.sessionToken) {
      throw buildApiError(sessionRes, sessionBody);
    }
    const sessionToken = sessionBody.sessionToken;
    const res = await apiFetch(`/api/fortigate/config?session=${encodeURIComponent(sessionToken)}`, {
      cache: 'no-store',
    });
    const body = await readJsonSafe<{ text: string } & ApiErrorLike>(res);
    if (!res.ok) {
      throw buildApiError(res, body);
    }
    if (!body?.text) {
      throw new Error('Respuesta no valida del servidor.');
    }
    const data = body as { text: string };
    setConfigText(data.text);
    setConfigExpiresAt(Date.now() + 30_000);
    setConfigSecondsLeft(30);
  }, []);

  const refreshDevice = useCallback(async () => {
    const res = await apiFetch('/api/fortigate/status');
    const body = await readJsonSafe<{ device: FortiDeviceInfo } & ApiErrorLike>(res);
    if (!res.ok) {
      throw buildApiError(res, body);
    }
    if (!body?.device) {
      throw new Error('Respuesta no valida del servidor.');
    }
    const data = body as { device: FortiDeviceInfo };
    setDevice(data.device);
  }, []);

  const loadLiveData = useCallback(async () => {
    const tasks: Promise<unknown>[] = [refreshDevice(), refreshInterfaces()];
    if (canViewConfig) {
      tasks.push(refreshConfig());
    }
    await Promise.all(tasks);
  }, [canViewConfig, refreshConfig, refreshDevice, refreshInterfaces]);

  useEffect(() => {
    setIsClientMounted(true);
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const h = await fetch(resolveApiUrl('/api/fortigate/health'));
        const hj = (await readJsonSafe<{ configured?: boolean; reachable?: boolean }>(h)) ?? {};
        if (cancelled) return;
        if (!hj.configured) {
          setFortiOnline(false);
          setInterfaces([]);
          setConfigText(OFFLINE_CONFIG_TEXT);
          setConfigExpiresAt(null);
          setConfigSecondsLeft(0);
          setDevice(null);
          toast({
            title: 'FortiGate fuera de linea',
            description: 'Faltan credenciales o configuracion de API en el servidor.',
            variant: 'destructive',
          });
          return;
        }
        if (!hj.reachable) {
          setFortiOnline(false);
          toast({
            title: 'FortiGate fuera de linea',
            description: 'Revise FORTIGATE_HOST, API key y conectividad.',
            variant: 'destructive',
          });
          setInterfaces([]);
          setConfigText(OFFLINE_CONFIG_TEXT);
          setConfigExpiresAt(null);
          setConfigSecondsLeft(0);
          setDevice(null);
          return;
        }
        setFortiOnline(true);
        await loadLiveData();
      } catch (e) {
        if (!cancelled) {
          setFortiOnline(false);
          setInterfaces([]);
          setConfigText(OFFLINE_CONFIG_TEXT);
          setConfigExpiresAt(null);
          setConfigSecondsLeft(0);
          setDevice(null);
          toast({
            title: 'FortiGate fuera de linea',
            description: String(e),
            variant: 'destructive',
          });
        }
      } finally {
        if (!cancelled) setBootstrapping(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [loadLiveData]);

  useEffect(() => {
    lanClientsSignatureRef.current = getLanClientsSignature(interfaces);
  }, [interfaces, getLanClientsSignature]);

  useEffect(() => {
    if (!fortiOnline || bootstrapping) return;

    let cancelled = false;
    let polling = false;
    // Reduce pressure on FortiGate API to avoid rate-limit responses.
    const intervalMs = 30000;

    const pollLanChanges = async () => {
      if (cancelled || polling) return;
      polling = true;
      try {
        const rows = await refreshInterfaces();
        if (cancelled) return;
        const nextSig = getLanClientsSignature(rows);
        const prevSig = lanClientsSignatureRef.current;
        if (prevSig && nextSig !== prevSig) {
          toast({
            title: 'Clientes LAN actualizados',
            description: 'Se detectaron cambios en equipos conectados/desconectados.',
          });
        }
        lanClientsSignatureRef.current = nextSig;
      } catch {
        // Polling silencioso; el estado offline ya lo maneja health/manual sync.
      } finally {
        polling = false;
      }
    };

    const timer = setInterval(() => {
      void pollLanChanges();
    }, intervalMs);

    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [bootstrapping, fortiOnline, getLanClientsSignature, refreshInterfaces]);

  useEffect(() => {
    if (!configExpiresAt) {
      setConfigSecondsLeft(0);
      return;
    }
    const updateExpiry = () => {
      const remainingMs = configExpiresAt - Date.now();
      if (remainingMs <= 0) {
        setConfigText(EXPIRED_CONFIG_TEXT);
        setConfigExpiresAt(null);
        setConfigSecondsLeft(0);
        return;
      }
      setConfigSecondsLeft(Math.ceil(remainingMs / 1000));
    };
    updateExpiry();
    const timer = setInterval(updateExpiry, 250);
    return () => clearInterval(timer);
  }, [configExpiresAt]);

  const filteredInterfaces = interfaces.filter(i => 
    i.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    i.ip.includes(searchTerm)
  );

  const toggleInterface = async (name: string) => {
    if (!fortiOnline) {
      toast({
        title: 'FortiGate fuera de linea',
        description: 'No se puede aplicar cambios mientras el equipo esta sin conexion.',
        variant: 'destructive',
      });
      return;
    }

    if (!canInterfaceAction) {
      toast({
        title: 'Sin permisos',
        description: 'Su rol no puede modificar el estado de las interfaces.',
        variant: 'destructive',
      });
      return;
    }

    const iface = interfaces.find(i => i.name === name);
    if (!iface) return;
    if (iface.protected && iface.status === 'up') {
      toast({
        title: 'Interfaz protegida',
        description:
          iface.protectedReason ||
          'No se puede apagar esta interfaz WAN: mantiene la conectividad del backend con el FortiGate.',
        variant: 'destructive',
      });
      return;
    }
    const next = iface.status === 'up' ? 'down' : 'up';
    try {
      const res = await apiFetch(`/api/fortigate/interfaces/${encodeURIComponent(name)}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: next }),
      });
      const j = (await res.json().catch(() => ({}))) as { error?: string; detail?: string };
      if (!res.ok) {
        toast({
          title: 'No se pudo actualizar la interfaz',
          description: j.detail || j.error || res.statusText,
          variant: 'destructive',
        });
        return;
      }
      toast({
        title: `Interfaz ${name}`,
        description: `Estado administrativo aplicado en el FortiGate: ${next.toUpperCase()}.`,
      });
      // Actualizacion optimista: evita que la UI quede "pegada" si falla el refresh inmediato.
      setInterfaces((prev) =>
        prev.map((i) => (i.name === name ? { ...i, status: next } : i)),
      );
      await new Promise((resolve) => setTimeout(resolve, 5000));
      try {
        let synced = false;
        for (let attempt = 0; attempt < 4; attempt += 1) {
          const rows = await refreshInterfaces();
          const updated = rows.find((r) => r.name === name);
          if (updated?.status === next) {
            synced = true;
            break;
          }
          await new Promise((resolve) => setTimeout(resolve, 1500));
        }
        if (!synced) {
          toast({
            title: 'Sincronizacion en curso',
            description: 'El cambio fue enviado, pero el estado aun no se refleja en la lectura del equipo.',
            variant: 'destructive',
          });
        }
      } catch {
        toast({
          title: 'Estado aplicado, sincronizacion pendiente',
          description: 'El cambio se aplico, pero no se pudo refrescar la lectura en este momento.',
          variant: 'destructive',
        });
      }
    } catch (e) {
      toast({ title: 'Error de red', description: String(e), variant: 'destructive' });
    }
  };

  const handleRefresh = async () => {
    setIsRefreshing(true);
    try {
      const h = await fetch(resolveApiUrl('/api/fortigate/health'));
      const hj = (await readJsonSafe<{ configured?: boolean; reachable?: boolean }>(h)) ?? {};
      if (hj.configured && hj.reachable) {
        setFortiOnline(true);
        await loadLiveData();
        toast({
          title: "Datos sincronizados",
          description: "Interfaces, dispositivo y configuración actualizados desde el FortiGate."
        });
      } else {
        setFortiOnline(false);
        setInterfaces([]);
        setDevice(null);
        setConfigText(OFFLINE_CONFIG_TEXT);
        setConfigExpiresAt(null);
        setConfigSecondsLeft(0);
        toast({
          title: "FortiGate fuera de linea",
          description: "No fue posible leer datos porque el equipo no responde.",
          variant: 'destructive',
        });
      }
    } catch (e) {
      toast({ title: 'Error', description: String(e), variant: 'destructive' });
    } finally {
      setIsRefreshing(false);
    }
  };

  const handleRefreshConfig = async () => {
    setIsConfigRefreshing(true);
    try {
      if (fortiOnline) {
        await refreshConfig();
        toast({
          title: "Configuracion actualizada",
          description: "Resumen generado desde CMDB (API REST)."
        });
      } else {
        toast({
          title: "FortiGate fuera de linea",
          description: "No se puede actualizar configuracion sin conexion.",
          variant: 'destructive',
        });
      }
    } catch (e) {
      toast({ title: 'Error', description: String(e), variant: 'destructive' });
    } finally {
      setIsConfigRefreshing(false);
    }
  };

  const handleDownloadConfig = () => {
    if (!configExpiresAt || !configText || configText === EXPIRED_CONFIG_TEXT || configText === OFFLINE_CONFIG_TEXT) {
      return;
    }
    const blob = new Blob([configText], { type: 'text/plain;charset=utf-8' });
    const objectUrl = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = objectUrl;
    anchor.download = `fortigate-config-${new Date().toISOString().replace(/[:.]/g, '-')}.txt`;
    document.body.appendChild(anchor);
    anchor.click();
    document.body.removeChild(anchor);
    URL.revokeObjectURL(objectUrl);
  };

  const handleAdminAction = async (action: string) => {
    if (!fortiOnline) {
      toast({
        title: "FortiGate fuera de linea",
        description: `${action}: accion bloqueada porque no hay conexion con el equipo.`,
        variant: 'destructive',
      });
      setIsManageDialogOpen(false);
      return;
    }

    try {
      if (action === "Reinicio de Hardware") {
        const res = await apiFetch('/api/fortigate/actions/reboot', { method: 'POST' });
        const j = (await res.json().catch(() => ({}))) as { error?: string };
        if (!res.ok) {
          toast({ title: 'Reinicio', description: j.error || res.statusText, variant: 'destructive' });
          return;
        }
        toast({ title: 'Reinicio iniciado', description: 'El FortiGate se reiniciará en breve.' });
      } else if (action === "Guardado de Memoria Flash") {
        const res = await apiFetch('/api/fortigate/actions/save-config', { method: 'POST' });
        const j = (await res.json().catch(() => ({}))) as { error?: string };
        if (!res.ok) {
          toast({ title: 'Guardar configuración', description: j.error || res.statusText, variant: 'destructive' });
          return;
        }
        toast({ title: 'Configuración', description: 'Orden de guardado enviada al FortiGate.' });
      } else if (action === "Prueba de Carga CPU") {
        const res = await apiFetch('/api/fortigate/actions/diagnostics');
        const j = (await res.json().catch(() => ({}))) as { source?: string; summary?: Record<string, unknown>; error?: string };
        if (!res.ok) {
          toast({ title: 'Diagnóstico', description: j.error || res.statusText, variant: 'destructive' });
          return;
        }
        const summary = JSON.stringify(j.summary ?? {}, null, 2).slice(0, 400);
        toast({ title: `Uso de recursos (${j.source})`, description: summary || 'Sin datos.' });
      } else if (action === "Apagado de Emergencia") {
        const res = await apiFetch('/api/fortigate/actions/shutdown', { method: 'POST' });
        const j = (await res.json().catch(() => ({}))) as { error?: string };
        if (!res.ok) {
          toast({ title: 'Apagado', description: j.error || res.statusText, variant: 'destructive' });
          return;
        }
        toast({ title: 'Apagado', description: 'Orden enviada al equipo (si el firmware lo permite).' });
      }
    } catch (e) {
      toast({ title: 'Error de red', description: String(e), variant: 'destructive' });
    }
    setIsManageDialogOpen(false);
  };

  const displayHostname = device?.hostname ?? 'FortiGate (fuera de linea)';
  const connectedClients = (() => {
    const parseExpiresTs = (value: string): number => {
      // Backend format: YYYY/MM/DD HH:MM:SS
      const normalized = value.trim().replace(" ", "T").replace(/\//g, "-");
      const ts = Date.parse(normalized);
      return Number.isFinite(ts) ? ts : 0;
    };

    const pickBestClientRow = (
      prev: (typeof rows)[number],
      row: (typeof rows)[number],
    ): (typeof rows)[number] => {
      const prevMonitor = prev.source === 'Device Monitor';
      const rowMonitor = row.source === 'Device Monitor';
      if (prevMonitor !== rowMonitor) {
        return rowMonitor ? row : prev;
      }

      if (prevMonitor && rowMonitor) {
        const prevSeen = typeof prev.lastSeenSeconds === 'number' ? prev.lastSeenSeconds : Number.MAX_SAFE_INTEGER;
        const rowSeen = typeof row.lastSeenSeconds === 'number' ? row.lastSeenSeconds : Number.MAX_SAFE_INTEGER;
        if (rowSeen !== prevSeen) return rowSeen < prevSeen ? row : prev;
      }

      const prevExp = parseExpiresTs(prev.expiresAt || '');
      const rowExp = parseExpiresTs(row.expiresAt || '');
      if (rowExp !== prevExp) return rowExp > prevExp ? row : prev;

      return prev;
    };

    const rows = interfaces.flatMap((iface) =>
      (iface.connectedClientDetails ?? []).map((c) => ({
        iface: iface.name.toLowerCase() === 'lan' ? 'Lan' : iface.name,
        hostname: c.hostname || '',
        ip: c.ip || '',
        mac: c.mac || '',
        capacity: iface.speed || '',
        source: c.source === 'dhcp' ? 'DHCP' : c.source === 'device-monitor' ? 'Device Monitor' : 'Desconocida',
        vci: c.vci || '',
        expiresAt: c.expiresAt || '',
        osVersion: c.osVersion || c.vci || '',
        status: c.status || (c.source === 'dhcp' ? 'leased' : 'online'),
        lastSeenSeconds: c.lastSeenSeconds ?? null,
      })),
    );

    const byIdentity = new Map<string, (typeof rows)[number]>();
    for (const row of rows) {
      const mac = row.mac.trim().toLowerCase();
      const key = `${row.ip.toLowerCase()}|${mac}`;
      const fallbackKey = `${row.hostname.toLowerCase()}|${row.ip.toLowerCase()}|${mac}`;
      const identity = mac ? `mac:${mac}` : key !== "|" ? key : fallbackKey;
      const prev = byIdentity.get(identity);
      if (!prev) {
        byIdentity.set(identity, row);
        continue;
      }
      const best = pickBestClientRow(prev, row);
      const other = best === prev ? row : prev;
      byIdentity.set(identity, {
        ...best,
        iface: best.iface || other.iface,
        hostname: best.hostname || other.hostname,
        ip: best.ip || other.ip,
        mac: best.mac || other.mac,
        capacity: best.capacity || other.capacity,
        vci: best.vci || other.vci,
        expiresAt: best.expiresAt || other.expiresAt,
        osVersion: best.osVersion || other.osVersion,
        status: best.status || other.status,
      });
    }

    return Array.from(byIdentity.values()).map((row) => ({
      ...row,
      hostname: row.hostname || 'cliente',
      ip: row.ip || '—',
      mac: row.mac || '—',
      capacity: row.capacity || '—',
      vci: row.vci || '—',
      osVersion: row.osVersion || 'No disponible',
      expiresAt: row.expiresAt || '—',
    }));
  })();

  if (!isClientMounted) {
    return (
      <div className="flex-1 overflow-auto p-4 md:p-8">
        <div className="text-sm text-muted-foreground">Cargando panel...</div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-auto p-4 md:p-8">
      {!fortiOnline && !bootstrapping && (
        <Alert className="mb-6 border-destructive/30 bg-destructive/5">
          <AlertCircle className="h-4 w-4 text-destructive" />
          <AlertTitle>FortiGate fuera de linea</AlertTitle>
          <AlertDescription>
            No se cargan datos simulados. Verifique credenciales, conectividad y permisos del API user
            para volver a estado en linea.
          </AlertDescription>
        </Alert>
      )}

      <header className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <Shield className="w-5 h-5 text-primary" />
            <span className="text-xs font-semibold text-muted-foreground uppercase tracking-widest">
              {bootstrapping ? 'Conectando…' : fortiOnline ? 'Dispositivo en Linea' : 'Fuera de Linea'}
            </span>
          </div>
          <div className="flex items-center gap-3">
            <h2 className="text-2xl font-bold font-headline">{displayHostname}</h2>
            <Badge
              variant="outline"
              className={fortiOnline ? "border-accent/50 text-accent" : "border-destructive/40 text-destructive"}
            >
              {fortiOnline ? "Online" : "Offline"}
            </Badge>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Link href="/">
            <Button variant="ghost" size="sm" className="text-muted-foreground hover:text-foreground">
              <Home className="w-4 h-4 mr-2" />
              Inicio
            </Button>
          </Link>
          <Button variant="outline" size="sm" onClick={handleRefresh} disabled={isRefreshing || bootstrapping}>
            <RefreshCw className={`w-4 h-4 mr-2 ${isRefreshing ? 'animate-spin' : ''}`} />
            Sincronizar
          </Button>
          {canAdminActions && (
            <Button variant="default" size="sm" onClick={() => setIsManageDialogOpen(true)} disabled={bootstrapping || !fortiOnline}>
              <Server className="w-4 h-4 mr-2" />
              Gestionar Dispositivo
            </Button>
          )}
        </div>
      </header>

      <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
        <TabsList className="bg-secondary/50 p-1 border border-border">
          <TabsTrigger value="interfaces" className="data-[state=active]:bg-background data-[state=active]:text-primary">
            <Zap className="w-4 h-4 mr-2" />
            Interfaces de Red
          </TabsTrigger>
          {canViewConfig && (
            <TabsTrigger value="config" className="data-[state=active]:bg-background data-[state=active]:text-primary">
              <Terminal className="w-4 h-4 mr-2" />
              Configuración Activa
            </TabsTrigger>
          )}
        </TabsList>

        <TabsContent value="interfaces" className="space-y-6 animate-in fade-in slide-in-from-bottom-2">
          <Card className="border-border bg-card/50 backdrop-blur-sm">
            <CardHeader className="flex flex-row items-center justify-between pb-2 space-y-0">
              <div>
                <CardTitle className="text-lg font-semibold">Estado de Interfaces</CardTitle>
                <CardDescription>Monitoreo técnico y control administrativo de puertos físicos</CardDescription>
              </div>
              <div className="relative w-full max-w-[240px]">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                <Input 
                  placeholder="Buscar interfaz o IP..." 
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
                      <th className="text-left py-3 px-4 font-medium">Nombre</th>
                      <th className="text-left py-3 px-4 font-medium">Estado Operativo</th>
                      <th className="text-left py-3 px-4 font-medium">Dirección IP / Máscara</th>
                      <th className="text-left py-3 px-4 font-medium">Tipo</th>
                      <th className="text-left py-3 px-4 font-medium">Capacidad</th>
                      <th className="text-left py-3 px-4 font-medium">Clientes</th>
                      {canInterfaceAction && (
                        <th className="text-right py-3 px-4 font-medium">Acción</th>
                      )}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {filteredInterfaces.length === 0 && (
                      <tr>
                        <td colSpan={canInterfaceAction ? 7 : 6} className="py-8 px-4 text-center text-muted-foreground">
                          {fortiOnline ? 'No hay interfaces para mostrar.' : 'FortiGate fuera de linea. Sin datos de interfaces.'}
                        </td>
                      </tr>
                    )}
                    {filteredInterfaces.map((iface) => (
                      <tr key={iface.name} className="hover:bg-primary/5 transition-colors group">
                        <td className="py-4 px-4 font-semibold text-foreground">
                          <div className="flex items-center gap-2">
                            {iface.name.toLowerCase() === 'lan' ? 'Lan' : iface.name}
                            <TooltipProvider>
                              <Tooltip>
                                <TooltipTrigger asChild>
                                  <Info className="w-3 h-3 text-muted-foreground cursor-help" />
                                </TooltipTrigger>
                                <TooltipContent>
                                  <p>Interfaz física del hardware principal</p>
                                </TooltipContent>
                              </Tooltip>
                            </TooltipProvider>
                          </div>
                        </td>
                        <td className="py-4 px-4">
                          <div className="flex items-center gap-2">
                            <div className={`w-2 h-2 rounded-full ${iface.status === 'up' ? 'bg-accent shadow-[0_0_8px_rgba(74,201,228,0.5)]' : 'bg-destructive shadow-[0_0_8px_rgba(239,68,68,0.5)]'}`} />
                            <span className={iface.status === 'up' ? 'text-accent' : 'text-destructive'}>
                              {iface.status === 'up' ? 'ACTIVA' : 'INACTIVA'}
                            </span>
                          </div>
                        </td>
                        <td className="py-4 px-4 font-mono text-muted-foreground">
                          {iface.ip}
                          {iface.mask && iface.mask !== '—' ? ` ${iface.mask}` : ''}
                        </td>
                        <td className="py-4 px-4 text-muted-foreground uppercase text-[10px] tracking-widest">{iface.type}</td>
                        <td className="py-4 px-4 text-muted-foreground">{iface.speed}</td>
                        <td className="py-4 px-4">
                          <div className="flex items-center">
                            <Badge variant="outline" className="font-mono">
                              {iface.connectedClients ?? 0}
                            </Badge>
                          </div>
                        </td>
                        {canInterfaceAction && (
                        <td className="py-4 px-4 text-right">
                          {iface.protected && iface.status === 'up' ? (
                            <TooltipProvider>
                              <Tooltip>
                                <TooltipTrigger asChild>
                                  <span className="inline-flex">
                                    <Button
                                      variant="ghost"
                                      size="icon"
                                      className="h-8 w-8 text-muted-foreground cursor-not-allowed opacity-60"
                                      disabled
                                      aria-label={`Interfaz ${iface.name} protegida`}
                                    >
                                      <Lock className="w-4 h-4" />
                                    </Button>
                                  </span>
                                </TooltipTrigger>
                                <TooltipContent side="left" className="max-w-xs">
                                  <p className="font-medium">Interfaz protegida</p>
                                  <p className="text-xs text-muted-foreground mt-1">
                                    {iface.protectedReason ||
                                      'No se puede apagar: mantiene internet y la conexion API backend ↔ FortiGate.'}
                                  </p>
                                </TooltipContent>
                              </Tooltip>
                            </TooltipProvider>
                          ) : (
                            <Button 
                              variant="ghost" 
                              size="icon" 
                              className={`h-8 w-8 transition-all ${iface.status === 'up' ? 'text-destructive hover:bg-destructive/10' : 'text-accent hover:bg-accent/10'}`}
                              onClick={() => void toggleInterface(iface.name)}
                            >
                              {iface.status === 'up' ? <PowerOff className="w-4 h-4" /> : <Power className="w-4 h-4" />}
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

          <Card className="border-border bg-card/50">
            <CardHeader>
              <CardTitle className="text-lg font-semibold">Detalle de Clientes LAN</CardTitle>
              <CardDescription>Vista detallada de clientes LAN con capacidad de interfaz (leases DHCP por hardware switch)</CardDescription>
            </CardHeader>
            <CardContent>
              {connectedClients.length === 0 ? (
                <p className="text-sm text-muted-foreground">No se detectaron clientes activos en este momento.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="text-muted-foreground border-b border-border">
                      <tr>
                        <th className="text-left py-2 px-3 font-medium">Interface</th>
                        <th className="text-left py-2 px-3 font-medium">Device</th>
                        <th className="text-left py-2 px-3 font-medium">MAC</th>
                        <th className="text-left py-2 px-3 font-medium">Capacidad</th>
                        <th className="text-left py-2 px-3 font-medium">IP</th>
                        <th className="text-left py-2 px-3 font-medium">Version S.O.</th>
                        <th className="text-left py-2 px-3 font-medium">Expires</th>
                        <th className="text-left py-2 px-3 font-medium">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {connectedClients.map((client, idx) => (
                        <tr key={`${client.iface}-${client.ip}-${client.mac}-${idx}`} className="hover:bg-primary/5 transition-colors">
                          <td className="py-2 px-3">
                            <Badge variant="outline" className="font-mono text-[10px]">{client.iface}</Badge>
                          </td>
                          <td className="py-2 px-3 font-medium">{client.hostname}</td>
                          <td className="py-2 px-3 font-mono text-xs text-muted-foreground">{client.mac}</td>
                          <td className="py-2 px-3 text-muted-foreground">{client.capacity}</td>
                          <td className="py-2 px-3 font-mono text-xs">{client.ip}</td>
                          <td className="py-2 px-3 text-xs text-muted-foreground">{client.osVersion}</td>
                          <td className="py-2 px-3 font-mono text-xs text-muted-foreground">{client.expiresAt}</td>
                          <td className="py-2 px-3">
                            <Badge variant={client.status === 'leased' || client.status === 'active' ? 'default' : 'secondary'} className="text-[10px]">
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
        </TabsContent>

        {canViewConfig && (
        <TabsContent value="config" className="space-y-6 animate-in fade-in slide-in-from-bottom-2">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Card className="lg:col-span-2 border-border bg-card/50 overflow-hidden">
              <CardHeader className="border-b border-border bg-background/30">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg font-semibold flex items-center gap-2">
                    <Terminal className="w-5 h-5 text-primary" />
                    Vista de Configuración de Sistema
                  </CardTitle>
                  <Button 
                    variant="outline" 
                    size="sm" 
                    onClick={() => void handleRefreshConfig()} 
                    disabled={isConfigRefreshing || bootstrapping || !fortiOnline}
                    className="h-8 border-primary/20 hover:bg-primary/10"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 mr-2 ${isConfigRefreshing ? 'animate-spin' : ''}`} />
                    Actualizar
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleDownloadConfig}
                    disabled={!configExpiresAt || isConfigRefreshing}
                    className="h-8 border-primary/20 hover:bg-primary/10"
                  >
                    <Download className="w-3.5 h-3.5 mr-2" />
                    Descargar
                  </Button>
                </div>
                <div className="mt-2 text-[11px] text-muted-foreground">
                  {configExpiresAt
                    ? `Disponible por ${configSecondsLeft}s (luego se oculta por seguridad).`
                    : 'La configuracion no esta disponible. Presione "Actualizar" para cargarla durante 30s.'}
                </div>
              </CardHeader>
              <CardContent className="p-0">
                <div className="relative">
                  {isConfigRefreshing && (
                    <div className="absolute inset-0 bg-background/60 backdrop-blur-[1px] z-10 flex items-center justify-center">
                      <div className="flex flex-col items-center gap-2">
                        <RefreshCw className="w-8 h-8 text-primary animate-spin" />
                        <span className="text-xs font-medium text-primary uppercase tracking-widest">Sincronizando CLI...</span>
                      </div>
                    </div>
                  )}
                  <pre className="config-viewer p-6 text-xs overflow-auto max-h-[600px] font-code bg-background/50 text-foreground/90 leading-relaxed">
                    {configText}
                  </pre>
                </div>
              </CardContent>
            </Card>

            <div className="space-y-6">
              <Card className="border-border bg-card/50">
                <CardHeader>
                  <CardTitle className="text-md font-semibold">Especificaciones Técnicas</CardTitle>
                  <CardDescription>Detalles del hardware operativo</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Modelo</span>
                    <span className="font-medium">{device?.model ?? '—'}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Versión de Firmware</span>
                    <span className="font-medium">{device?.version ?? '—'}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Tiempo de Actividad</span>
                    <span className="font-medium">{device?.uptime ?? '—'}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Número de Serie</span>
                    <span className="font-mono text-xs">{device?.serial ?? '—'}</span>
                  </div>
                </CardContent>
              </Card>

              <div className="p-6 rounded-xl border border-dashed border-border bg-muted/20 text-center">
                <p className="text-xs text-muted-foreground">Utilice la pestaña &quot;Configuración Activa&quot; para auditar políticas de seguridad y reglas de NAT.</p>
              </div>
            </div>
          </div>
        </TabsContent>
        )}
      </Tabs>

      {canAdminActions && (
      <Dialog open={isManageDialogOpen} onOpenChange={setIsManageDialogOpen}>
        <DialogContent className="sm:max-w-[425px] border-primary/20 bg-card">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-xl">
              <Settings className="w-6 h-6 text-primary" />
              Gestión Avanzada
            </DialogTitle>
            <DialogDescription className="text-sm">
              Acciones administrativas críticas para el nodo <strong>{displayHostname}</strong>.
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid grid-cols-1 gap-3">
              <Button variant="outline" className="justify-start gap-4 h-14 border-border/50 hover:border-accent/50 hover:bg-accent/5" onClick={() => void handleAdminAction("Reinicio de Hardware")}>
                <div className="p-2 bg-accent/10 rounded-lg">
                  <RotateCcw className="w-5 h-5 text-accent" />
                </div>
                <div className="text-left">
                  <div className="text-sm font-bold">Reiniciar Sistema</div>
                  <div className="text-[10px] text-muted-foreground uppercase tracking-tighter">Ciclo de encendido completo</div>
                </div>
              </Button>
              
              <Button variant="outline" className="justify-start gap-4 h-14 border-border/50 hover:border-primary/50 hover:bg-primary/5" onClick={() => void handleAdminAction("Guardado de Memoria Flash")}>
                <div className="p-2 bg-primary/10 rounded-lg">
                  <Save className="w-5 h-5 text-primary" />
                </div>
                <div className="text-left">
                  <div className="text-sm font-bold">Consolidar Cambios</div>
                  <div className="text-[10px] text-muted-foreground uppercase tracking-tighter">Guardar configuración en Flash</div>
                </div>
              </Button>
              
              <Button variant="outline" className="justify-start gap-4 h-14 border-border/50 hover:border-foreground/30 hover:bg-foreground/5" onClick={() => void handleAdminAction("Prueba de Carga CPU")}>
                <div className="p-2 bg-foreground/10 rounded-lg">
                  <Cpu className="w-5 h-5 text-foreground" />
                </div>
                <div className="text-left">
                  <div className="text-sm font-bold">Test de Diagnóstico</div>
                  <div className="text-[10px] text-muted-foreground uppercase tracking-tighter">Lectura de uso CPU/RAM vía API</div>
                </div>
              </Button>
              
              <div className="pt-4 mt-2 border-t border-border">
                <Button variant="destructive" className="w-full justify-start gap-4 h-14 shadow-lg shadow-destructive/10" onClick={() => void handleAdminAction("Apagado de Emergencia")}>
                  <div className="p-2 bg-white/10 rounded-lg">
                    <PowerOff className="w-5 h-5" />
                  </div>
                  <div className="text-left">
                    <div className="text-sm font-bold">Apagar Dispositivo</div>
                    <div className="text-[10px] text-destructive-foreground/70 uppercase tracking-tighter">Solo si el firmware expone apagado por API</div>
                  </div>
                </Button>
              </div>
            </div>
          </div>
          <DialogFooter className="sm:justify-center">
            <DialogClose asChild>
              <Button type="button" variant="ghost" className="text-xs text-muted-foreground">Cancelar operación</Button>
            </DialogClose>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      )}
    </div>
  );
}
