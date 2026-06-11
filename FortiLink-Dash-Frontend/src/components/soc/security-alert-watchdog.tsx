'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { AlertTriangle, Ban, ShieldAlert, VolumeX } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { useAuth } from '@/contexts/auth-context';
import { toast } from '@/hooks/use-toast';
import { getEmergencyShownIds, markEmergencyShown } from '@/lib/soc/alert-watch-storage';
import {
  EmergencySiren,
  armEmergencyAudio,
  initEmergencySirenChannel,
  registerEmergencyAudioArm,
} from '@/lib/soc/emergency-sound';
import {
  enforceAlert,
  fetchAlerts,
  type SecurityAlert,
} from '@/lib/soc/api';

const POLL_MS = 12_000;
const SEVERITY_ORDER: Record<string, number> = {
  critical: 4,
  high: 3,
  medium: 2,
  low: 1,
};

function sortByUrgency(a: SecurityAlert, b: SecurityAlert): number {
  const sa = SEVERITY_ORDER[a.severity] ?? 0;
  const sb = SEVERITY_ORDER[b.severity] ?? 0;
  if (sb !== sa) return sb - sa;
  return b.id - a.id;
}

function canBlock(alert: SecurityAlert): boolean {
  return alert.ruleId === 'V2' && Boolean(alert.userLabel || alert.srcIp);
}

function pushBrowserNotification(alert: SecurityAlert): void {
  if (typeof window === 'undefined' || !('Notification' in window)) return;
  if (Notification.permission !== 'granted') return;
  try {
    const n = new Notification('⚠ Alerta de ciberseguridad — FortiLink', {
      body: alert.message,
      tag: `fortilink-alert-${alert.id}`,
      requireInteraction: true,
    });
    n.onclick = () => window.focus();
  } catch {
    /* ignorar */
  }
}

export function SecurityAlertWatchdog() {
  const { hasPermission } = useAuth();
  const enabled = hasPermission('soc:view');
  const canAct = hasPermission('soc:action');

  const sirenRef = useRef<EmergencySiren | null>(null);
  const queueRef = useRef<SecurityAlert[]>([]);
  const baselineIdsRef = useRef<Set<number> | null>(null);
  const soundSilencedForIdRef = useRef<number | null>(null);

  const [emergencyAlert, setEmergencyAlert] = useState<SecurityAlert | null>(null);
  const [responseAlert, setResponseAlert] = useState<SecurityAlert | null>(null);
  const [blocking, setBlocking] = useState(false);

  const stopSound = useCallback(() => {
    sirenRef.current?.stop();
    sirenRef.current = null;
  }, []);

  const startSound = useCallback(async () => {
    if (!sirenRef.current) {
      sirenRef.current = new EmergencySiren();
    }
    await sirenRef.current.start();
  }, []);

  const showNextFromQueue = useCallback(() => {
    const next = queueRef.current.shift();
    if (next) {
      setEmergencyAlert(next);
    } else {
      setEmergencyAlert(null);
      stopSound();
    }
  }, [stopSound]);

  const triggerEmergency = useCallback(
    (alert: SecurityAlert) => {
      if (emergencyAlert?.id === alert.id || responseAlert?.id === alert.id) return;
      if (emergencyAlert) {
        queueRef.current.push(alert);
        queueRef.current.sort(sortByUrgency);
        return;
      }
      setEmergencyAlert(alert);
      if (document.hidden) {
        pushBrowserNotification(alert);
      }
    },
    [emergencyAlert, responseAlert],
  );

  const poll = useCallback(async () => {
    if (!enabled) return;
    try {
      const { items } = await fetchAlerts('open');

      if (baselineIdsRef.current === null) {
        baselineIdsRef.current = new Set(items.map((a) => a.id));
        return;
      }

      const silenced = getEmergencyShownIds();
      const fresh = items
        .filter((a) => !baselineIdsRef.current!.has(a.id) && !silenced.has(a.id))
        .sort(sortByUrgency);

      if (fresh.length > 0) {
        markEmergencyShown(fresh[0].id);
        triggerEmergency(fresh[0]);
      }
    } catch {
      /* red silencioso en poll */
    }
  }, [enabled, triggerEmergency]);

  useEffect(() => {
    if (!emergencyAlert) {
      stopSound();
      soundSilencedForIdRef.current = null;
      return;
    }
    if (soundSilencedForIdRef.current === emergencyAlert.id) {
      return;
    }
    let cancelled = false;
    const run = async () => {
      if (soundSilencedForIdRef.current === emergencyAlert.id) return;
      await armEmergencyAudio();
      if (cancelled || soundSilencedForIdRef.current === emergencyAlert.id) return;
      await startSound();
    };
    void run();
    const retry1 = window.setTimeout(() => void run(), 400);
    const retry2 = window.setTimeout(() => void run(), 1200);
    return () => {
      cancelled = true;
      window.clearTimeout(retry1);
      window.clearTimeout(retry2);
    };
  }, [emergencyAlert, startSound, stopSound]);

  useEffect(() => {
    if (!enabled) return;
    void initEmergencySirenChannel();
    registerEmergencyAudioArm();
    const keepAlive = window.setInterval(() => {
      if (sirenRef.current?.isRunning()) return;
      void armEmergencyAudio();
    }, 8000);
    if (typeof window !== 'undefined' && 'Notification' in window && Notification.permission === 'default') {
      void Notification.requestPermission();
    }
    void poll();
    const id = setInterval(() => void poll(), POLL_MS);
    return () => {
      clearInterval(id);
      window.clearInterval(keepAlive);
      stopSound();
    };
  }, [enabled, poll, stopSound]);

  const handleSilence = () => {
    stopSound();
    if (emergencyAlert) {
      soundSilencedForIdRef.current = emergencyAlert.id;
    }
  };

  const handleAttend = () => {
    if (emergencyAlert) {
      const alert = emergencyAlert;
      stopSound();
      setEmergencyAlert(null);
      setResponseAlert(alert);
    }
  };

  const handleBlock = async () => {
    if (!responseAlert || !canAct) return;
    setBlocking(true);
    try {
      await enforceAlert(responseAlert.id);
      toast({
        title: 'Dispositivo bloqueado',
        description: `Acción aplicada para alerta #${responseAlert.id}. Registro en pestaña Alertas.`,
      });
      setResponseAlert(null);
      showNextFromQueue();
    } catch (e) {
      toast({
        title: 'No se pudo bloquear',
        description: e instanceof Error ? e.message : 'Error',
        variant: 'destructive',
      });
    } finally {
      setBlocking(false);
    }
  };

  const closeResponse = () => {
    setResponseAlert(null);
    showNextFromQueue();
  };

  if (!enabled) return null;

  return (
    <>
      {emergencyAlert && (
        <div
          className="fixed inset-0 z-[200] flex items-center justify-center bg-red-950/90 p-4 backdrop-blur-sm"
          role="alertdialog"
          aria-labelledby="emergency-alert-title"
          aria-modal="true"
        >
          <div className="animate-pulse absolute inset-0 bg-red-600/20" aria-hidden />
          <div className="relative z-10 w-full max-w-lg rounded-2xl border-4 border-red-500 bg-background p-8 shadow-2xl shadow-red-500/40">
            <div className="flex flex-col items-center text-center">
              <div className="mb-4 flex h-20 w-20 items-center justify-center rounded-full bg-red-600 text-white shadow-lg shadow-red-600/50">
                <ShieldAlert className="h-12 w-12 animate-bounce" />
              </div>
              <Badge className="mb-3 bg-red-600 text-white hover:bg-red-600">
                {emergencyAlert.severity.toUpperCase()} · {emergencyAlert.ruleId}
              </Badge>
              <h2 id="emergency-alert-title" className="text-2xl font-black uppercase tracking-wide text-red-600">
                Alerta de ciberseguridad
              </h2>
              <p className="mt-4 text-base font-medium leading-relaxed">{emergencyAlert.message}</p>
              <p className="mt-2 text-sm text-muted-foreground">
                {[emergencyAlert.userLabel, emergencyAlert.srcIp, emergencyAlert.target]
                  .filter(Boolean)
                  .join(' · ')}
              </p>
              <p className="mt-2 text-xs text-muted-foreground">
                La alerta permanece registrada en SOC → Alertas
              </p>
              <div className="mt-8 flex w-full flex-col gap-3 sm:flex-row sm:justify-center">
                <Button
                  type="button"
                  size="lg"
                  variant="outline"
                  className="min-h-12 flex-1 border-2 text-base"
                  onClick={handleSilence}
                >
                  <VolumeX className="mr-2 h-5 w-5" />
                  Silenciar
                </Button>
                <Button
                  type="button"
                  size="lg"
                  className="min-h-12 flex-1 bg-red-600 text-base hover:bg-red-700"
                  onClick={handleAttend}
                >
                  <AlertTriangle className="mr-2 h-5 w-5" />
                  Atender y bloquear
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {responseAlert && (
        <div
          className="fixed inset-0 z-[210] flex items-center justify-center bg-black/85 p-4"
          role="dialog"
          aria-labelledby="response-alert-title"
          aria-modal="true"
        >
          <div className="w-full max-w-md rounded-2xl border border-border bg-card p-6 shadow-xl">
            <h2 id="response-alert-title" className="text-xl font-bold">
              Respuesta a la alerta #{responseAlert.id}
            </h2>
            <p className="mt-2 text-sm text-muted-foreground">{responseAlert.message}</p>
            <dl className="mt-4 space-y-2 rounded-lg bg-muted/50 p-4 text-sm">
              {responseAlert.userLabel && (
                <div className="flex justify-between gap-2">
                  <dt className="text-muted-foreground">Usuario</dt>
                  <dd className="font-mono font-medium">{responseAlert.userLabel}</dd>
                </div>
              )}
              {responseAlert.srcIp && (
                <div className="flex justify-between gap-2">
                  <dt className="text-muted-foreground">IP origen</dt>
                  <dd className="font-mono font-medium">{responseAlert.srcIp}</dd>
                </div>
              )}
              <div className="flex justify-between gap-2">
                <dt className="text-muted-foreground">Regla</dt>
                <dd>{responseAlert.ruleId}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-muted-foreground">Severidad</dt>
                <dd className="capitalize">{responseAlert.severity}</dd>
              </div>
            </dl>
            <div className="mt-6 flex flex-col gap-2">
              {canAct && canBlock(responseAlert) && (
                <Button
                  type="button"
                  variant="destructive"
                  size="lg"
                  className="w-full"
                  disabled={blocking}
                  onClick={() => void handleBlock()}
                >
                  <Ban className="mr-2 h-5 w-5" />
                  {blocking ? 'Bloqueando…' : 'Bloquear dispositivo atacante'}
                </Button>
              )}
              {canAct && !canBlock(responseAlert) && responseAlert.srcIp && (
                <Button
                  type="button"
                  variant="destructive"
                  size="lg"
                  className="w-full"
                  disabled={blocking}
                  onClick={() => void handleBlock()}
                >
                  <Ban className="mr-2 h-5 w-5" />
                  Bloquear IP {responseAlert.srcIp}
                </Button>
              )}
              <Button type="button" variant="secondary" className="w-full" asChild>
                <Link href="/dashboard/soc/alerts">Ver en pestaña Alertas</Link>
              </Button>
              <Button type="button" variant="ghost" className="w-full" onClick={closeResponse}>
                Cerrar (alerta sigue abierta en SOC)
              </Button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
