export type ComplianceCategory = {
  applied: number;
  total: number;
  pct: number;
  missing: string[];
};

export type SocComplianceReport = {
  timestamp: string;
  schema_version: string;
  overall_pct: number;
  alerts?: string[];
  fortilink?: {
    api_user?: string;
    syslog_host?: string;
    syslog_port?: number;
    web_filter_baseline?: boolean;
  };
  fortigate?: {
    host?: string;
    firmware?: string;
    model?: string;
  };
  compliance: Record<string, ComplianceCategory>;
  normative?: Record<
    string,
    { score: number; max: number; compliant: boolean }
  >;
  soc_objects?: {
    SOC_BLOCKLIST?: { exists: boolean; member_count: number };
    SOC_URL_BLOCKLIST?: { exists: boolean; member_count?: number };
  };
};

export type BlockedIpEntry = {
  ip: string;
  comment?: string;
};

export type BlockedMacEntry = {
  mac: string;
  comment?: string;
};

export type BlockedUrlEntry = {
  id?: number;
  url?: string;
  type?: string;
  action?: string;
  status?: string;
};

export type BlockIpResult = {
  success?: boolean;
  status?: string;
  message?: string;
};
