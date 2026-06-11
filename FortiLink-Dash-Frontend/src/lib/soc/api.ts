import { apiFetch } from '@/lib/auth/api';
import type {
  AlertsSummary,
  BlockIpResult,
  BlockedIpEntry,
  BlockedMacEntry,
  BlockedUrlEntry,
  SecurityAlert,
  SocComplianceReport,
} from './types';

export type { SecurityAlert, AlertsSummary };

export async function parseApiError(res: Response): Promise<string> {
  const text = await res.text();
  if (!text) return `Error HTTP ${res.status}`;
  try {
    const body = JSON.parse(text) as {
      detail?: string | { message?: string };
      error?: string;
      message?: string;
    };
    if (typeof body.detail === 'string') return body.detail;
    if (body.detail && typeof body.detail === 'object' && body.detail.message) {
      return String(body.detail.message);
    }
    if (body.message) return body.message;
    if (body.error) return body.error;
    return text.slice(0, 200);
  } catch {
    return text.slice(0, 200);
  }
}

export async function fetchCompliance(): Promise<SocComplianceReport> {
  const res = await apiFetch('/api/soc/baseline/compliance', { cache: 'no-store' });
  if (!res.ok) throw new Error(await parseApiError(res));
  return res.json() as Promise<SocComplianceReport>;
}

export async function fetchBlockedIps(): Promise<{
  items: BlockedIpEntry[];
  ips: string[];
  count: number;
  baseline_required?: boolean;
  message?: string;
}> {
  const res = await apiFetch('/api/soc/blocks/ips', { cache: 'no-store' });
  if (!res.ok) throw new Error(await parseApiError(res));
  const data = (await res.json()) as {
    items?: BlockedIpEntry[];
    ips?: string[];
    count?: number;
    baseline_required?: boolean;
    message?: string;
  };
  const items =
    data.items ??
    (data.ips ?? []).map((ip) => ({
      ip,
      comment: '',
    }));
  return {
    items,
    ips: data.ips ?? items.map((row) => row.ip),
    count: data.count ?? items.length,
    baseline_required: data.baseline_required,
    message: data.message,
  };
}

export async function fetchBlockedMacs(): Promise<{
  items: BlockedMacEntry[];
  macs: string[];
  count: number;
  baseline_required?: boolean;
  message?: string;
}> {
  const res = await apiFetch('/api/soc/blocks/macs', { cache: 'no-store' });
  if (!res.ok) throw new Error(await parseApiError(res));
  const data = (await res.json()) as {
    items?: BlockedMacEntry[];
    macs?: string[];
    count?: number;
    baseline_required?: boolean;
    message?: string;
  };
  const items =
    data.items ??
    (data.macs ?? []).map((mac) => ({
      mac,
      comment: '',
    }));
  return {
    items,
    macs: data.macs ?? items.map((row) => row.mac),
    count: data.count ?? items.length,
    baseline_required: data.baseline_required,
    message: data.message,
  };
}

export async function fetchBlockedUrls(): Promise<{
  urls: BlockedUrlEntry[];
  count: number;
}> {
  const res = await apiFetch('/api/soc/blocks/urls', { cache: 'no-store' });
  if (!res.ok) throw new Error(await parseApiError(res));
  const data = (await res.json()) as { urls?: BlockedUrlEntry[]; count?: number };
  const urls = data.urls ?? [];
  return { urls, count: data.count ?? urls.length };
}

async function readJsonResult<T>(res: Response): Promise<T> {
  const text = await res.text();
  if (!text) return {} as T;
  try {
    return JSON.parse(text) as T;
  } catch {
    return {} as T;
  }
}

export async function blockIp(ip: string, comment: string): Promise<BlockIpResult> {
  const res = await apiFetch('/api/soc/blocks/ips', {
    method: 'POST',
    body: JSON.stringify({ ip, comment }),
  });
  const body = await readJsonResult<BlockIpResult & { message?: string }>(res);
  if (!res.ok) throw new Error(body.message || `Error HTTP ${res.status}`);
  return body;
}

export async function unblockIp(ip: string): Promise<BlockIpResult> {
  const res = await apiFetch(`/api/soc/blocks/ips/${encodeURIComponent(ip)}`, {
    method: 'DELETE',
  });
  const body = await readJsonResult<BlockIpResult & { message?: string }>(res);
  if (!res.ok) {
    throw new Error(body.message || `Error HTTP ${res.status}`);
  }
  return body;
}

export async function blockUrl(
  url: string,
  urlType: 'simple' | 'wildcard' | 'regex' = 'simple',
): Promise<BlockIpResult> {
  const res = await apiFetch('/api/soc/blocks/urls', {
    method: 'POST',
    body: JSON.stringify({ url, url_type: urlType, action: 'block' }),
  });
  const body = await readJsonResult<BlockIpResult & { message?: string }>(res);
  if (!res.ok) throw new Error(body.message || `Error HTTP ${res.status}`);
  return body;
}

export async function unblockUrl(url: string): Promise<BlockIpResult> {
  const res = await apiFetch(`/api/soc/blocks/urls?url=${encodeURIComponent(url)}`, {
    method: 'DELETE',
  });
  const body = await readJsonResult<BlockIpResult & { message?: string }>(res);
  if (!res.ok) throw new Error(body.message || `Error HTTP ${res.status}`);
  return body;
}

export type BlockAuditEntry = {
  id: number;
  blockType: string;
  target: string;
  status: string;
  reason: string;
  comment: string;
  source: string;
  blockedBy: string | null;
  fortigateApplied: boolean;
  createdAt: string | null;
  releasedAt: string | null;
};

export async function fetchBlockAudit(status?: 'active' | 'released'): Promise<{
  items: BlockAuditEntry[];
  count: number;
}> {
  const q = status ? `?status=${status}` : '';
  const res = await apiFetch(`/api/soc/blocks/audit${q}`, { cache: 'no-store' });
  if (!res.ok) throw new Error(await parseApiError(res));
  return res.json() as Promise<{ items: BlockAuditEntry[]; count: number }>;
}

export async function enforceBlock(params: {
  block_type: 'ip' | 'mac' | 'url' | 'user';
  target: string;
  comment?: string;
  reason?: string;
  source?: string;
  also_block_ip?: boolean;
}): Promise<BlockIpResult & { auditRecorded?: boolean }> {
  const res = await apiFetch('/api/soc/blocks/enforce', {
    method: 'POST',
    body: JSON.stringify({
      block_type: params.block_type,
      target: params.target,
      comment: params.comment ?? '',
      reason: params.reason ?? 'misuse_analytics',
      source: params.source ?? 'analytics',
      also_block_ip: params.also_block_ip ?? true,
    }),
  });
  const body = await readJsonResult<BlockIpResult & { message?: string; auditRecorded?: boolean }>(res);
  if (!res.ok) throw new Error(body.message || `Error HTTP ${res.status}`);
  return body;
}

export async function blockMac(mac: string, comment: string): Promise<BlockIpResult> {
  const res = await apiFetch('/api/soc/blocks/mac', {
    method: 'POST',
    body: JSON.stringify({ mac, comment, source: 'soc_panel', reason: 'manual' }),
  });
  const body = await readJsonResult<BlockIpResult & { message?: string }>(res);
  if (!res.ok) throw new Error(body.message || `Error HTTP ${res.status}`);
  return body;
}

export async function unblockMac(mac: string): Promise<BlockIpResult> {
  const res = await apiFetch(`/api/soc/blocks/mac/${encodeURIComponent(mac)}`, {
    method: 'DELETE',
  });
  const body = await readJsonResult<BlockIpResult & { message?: string }>(res);
  if (!res.ok) throw new Error(body.message || `Error HTTP ${res.status}`);
  return body;
}

export async function fetchAlertsSummary(): Promise<AlertsSummary> {
  const res = await apiFetch('/api/soc/alerts/summary', { cache: 'no-store' });
  if (!res.ok) throw new Error(await parseApiError(res));
  const data = (await res.json()) as AlertsSummary & { success?: boolean };
  return {
    open: data.open ?? 0,
    openHigh: data.openHigh ?? 0,
    acked: data.acked ?? 0,
    resolved: data.resolved ?? 0,
  };
}

export async function fetchAlerts(status?: 'open' | 'acked' | 'resolved'): Promise<{
  items: SecurityAlert[];
  count: number;
}> {
  const q = status ? `?status=${status}` : '';
  const res = await apiFetch(`/api/soc/alerts${q}`, { cache: 'no-store' });
  if (!res.ok) throw new Error(await parseApiError(res));
  const data = (await res.json()) as { items?: SecurityAlert[]; count?: number };
  return { items: data.items ?? [], count: data.count ?? 0 };
}

export async function evaluateAlerts(): Promise<{ created: number; alertIds: number[] }> {
  const res = await apiFetch('/api/soc/alerts/evaluate', { method: 'POST' });
  if (!res.ok) throw new Error(await parseApiError(res));
  const data = (await res.json()) as { created?: number; alertIds?: number[] };
  return { created: data.created ?? 0, alertIds: data.alertIds ?? [] };
}

export async function ackAlert(id: number, note = ''): Promise<void> {
  const res = await apiFetch(`/api/soc/alerts/${id}`, {
    method: 'PATCH',
    body: JSON.stringify({ status: 'acked', note }),
  });
  if (!res.ok) throw new Error(await parseApiError(res));
}

export async function resolveAlert(id: number, note = ''): Promise<void> {
  const res = await apiFetch(`/api/soc/alerts/${id}`, {
    method: 'PATCH',
    body: JSON.stringify({ status: 'resolved', note }),
  });
  if (!res.ok) throw new Error(await parseApiError(res));
}

export async function enforceAlert(id: number): Promise<void> {
  const res = await apiFetch(`/api/soc/alerts/${id}/enforce`, { method: 'POST' });
  if (!res.ok) throw new Error(await parseApiError(res));
}
