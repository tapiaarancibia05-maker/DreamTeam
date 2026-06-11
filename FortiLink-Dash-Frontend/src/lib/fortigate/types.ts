export type FortiDirectLanClient = {
  port: string;
  iface: string;
  device: string;
  mac: string;
  capacity: string;
  ip: string;
  osVersion: string;
  status: string;
};

export interface FortiInterface {
  name: string;
  status: 'up' | 'down';
  ip: string;
  mask: string;
  type: string;
  speed: string;
  protected?: boolean;
  protectedReason?: string;
  connectedClients?: number;
  connectedHostnames?: string[];
  connectedClientDetails?: Array<{
    hostname?: string;
    ip?: string;
    mac?: string;
    source?: string;
    vci?: string;
    status?: string;
    reserved?: boolean;
    expiresAt?: string;
    osVersion?: string;
    lastSeenSeconds?: number | null;
  }>;
}

export interface FortiDeviceInfo {
  hostname: string;
  mgmtIp: string;
  model: string;
  serial: string;
  version: string;
  uptime: string;
}

export interface FortiGateApiEnvelope<T> {
  http_status?: number;
  results?: T;
  status?: string;
  error?: number;
  message?: string;
}
