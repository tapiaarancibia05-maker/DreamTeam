export type CiscoDeviceInfo = {
  hostname: string;
  model: string;
  iosVersion: string;
  serial: string;
  managementIp: string | null;
};

export type CiscoLanClient = {
  port: string;
  device: string;
  mac: string;
  capacity: string;
  portMaxCapacity?: string;
  ip: string;
  osVersion: string;
  status: string;
  source?: string;
};

export type CiscoInterface = {
  name: string;
  description: string;
  connectedDeviceType?: string;
  configDescription?: string | null;
  status: 'up' | 'down';
  statusLabel?: string;
  linkStatus: string;
  vlan: number;
  duplex: string;
  speed: string;
  speedLabel?: string;
  mediaType: string;
  ip: string;
  mask: string;
  type: string;
  protected?: boolean;
  protectedReason?: string;
  connectedMacs?: string[];
  connectedIp?: string;
  connectedClients?: number;
  connectedHostnames?: string[];
};
