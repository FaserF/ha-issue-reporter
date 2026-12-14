export interface HassLike {
  callWS<T = unknown>(msg: Record<string, unknown>): Promise<T>;
  callService?(domain: string, service: string, data?: Record<string, unknown>): Promise<unknown>;
  states?: Record<string, { state: string; attributes: Record<string, unknown> }>;
  user?: { is_admin?: boolean };
}

export interface PendingDraft {
  draft_id: string;
  target_key: string;
  repo: string;
  title: string;
  severity: string;
  occurrences: number;
  first_seen: string;
  last_seen: string;
  body_preview: string;
}

export interface SecurityFinding {
  finding_id: string;
  domain: string;
  integration_name: string;
  repo: string | null;
  source: string;
  severity: string;
  title: string;
  summary: string;
  advisory_url: string;
  package: string;
  installed_version: string;
  fixed_version: string;
}

export interface SentinelSnapshot {
  instance_id: string;
  profiles: string[];
  stats: {
    scanned: number;
    submitted: number;
    suppressed: number;
    pending_drafts: number;
    security_findings: number;
    analytics_reports: number;
    last_scan: string | null;
    last_security_scan: string | null;
  };
  drafts: PendingDraft[];
  security_findings: SecurityFinding[];
  options: {
    dry_run: boolean;
    require_approval: boolean;
    strict_entropy_guard: boolean;
    security_scan_enabled: boolean;
    min_severity: string;
    sidebar_panel: boolean;
  };
}
