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

export interface ReporterSnapshot {
  stats: {
    scanned: number;
    submitted: number;
    suppressed: number;
    pending_drafts: number;
    last_scan: string | null;
  };
  drafts: PendingDraft[];
  options: {
    dry_run: boolean;
    require_approval: boolean;
    strict_entropy_guard: boolean;
    min_severity: string;
    sidebar_panel: boolean;
  };
}
