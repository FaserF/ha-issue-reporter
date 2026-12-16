import { LitElement, css, html, svg } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import type {
  EcosystemPair,
  HassLike,
  LearnedRule,
  LocalHint,
  PendingDraft,
  SecurityFinding,
  SentinelSnapshot,
} from "../../shared/types";
import { type HaNavItem, haPanelShellStyles, renderHaNav, renderHaTopBar } from "./ha-panel-shell";
import "./report-issue-tab";

@customElement("ha-sentinel-panel")
export class HaSentinelPanel extends LitElement {
  @property({ attribute: false }) public hass?: HassLike;
  @property({ type: Boolean }) public narrow = false;
  @state() private _tab: "triage" | "report" | "ecosystem" | "security" | "rules" = "triage";
  @state() private _snap?: SentinelSnapshot;
  @state() private _busy = false;
  @state() private _error = "";

  static styles = [
    haPanelShellStyles,
    css`
    h3 { margin: 0 0 10px; font-size: 1rem; }
    .sub { font-size: 0.8rem; color: var(--muted); margin-bottom: 12px; }
    button { border: 1px solid var(--border); border-radius: 8px; padding: 7px 13px; cursor: pointer; font: inherit; background: var(--surface); color: var(--primary-text-color); }
    button.primary { background: var(--accent); color: var(--accent-fg, #fff); border-color: transparent; }
    button.danger { background: var(--neg); color: #fff; border-color: transparent; }
    .stats { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin-bottom: 14px; }
    @media (min-width: 640px) {
      .stats { grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 12px; }
    }
    .stat, .card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--card-radius, 12px); padding: 14px; }
    .stat .v { font-size: 1.45rem; font-weight: 700; color: var(--accent); }
    .stat .k { font-size: 0.78rem; color: var(--muted); }
    .list { display: flex; flex-direction: column; gap: 12px; }
    .meta { font-size: 0.82rem; color: var(--muted); margin: 4px 0 8px; }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.72rem; font-weight: 700; text-transform: uppercase; margin-right: 6px; background: var(--surface-2); }
    .sev-critical, .sev-high { background: var(--neg); color: #fff; }
    .sev-medium { background: var(--warn); color: #111; }
    pre { white-space: pre-wrap; background: var(--surface-2); padding: 10px; border-radius: 8px; font-size: 0.8rem; max-height: 180px; overflow: auto; }
    .row { display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
    .toggle { display: flex; align-items: center; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid var(--border); }
    .err { color: var(--neg); margin-bottom: 12px; }
    .grid2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; }
    a { color: var(--accent); }
  `,
  ];

  protected willUpdate(changed: Map<string, unknown>): void {
    if (changed.has("hass") && this.hass && !this._snap && !this._busy) {
      queueMicrotask(() => {
        if (this.hass && !this._snap && !this._busy) {
          void this._load();
        }
      });
    }
  }

  private async _load(): Promise<void> {
    if (!this.hass) return;
    this._busy = true;
    this._error = "";
    try {
      this._snap = await this.hass.callWS<SentinelSnapshot>({ type: "ha_sentinel/snapshot" });
    } catch (err) {
      this._error = err instanceof Error ? err.message : String(err);
    } finally {
      this._busy = false;
    }
  }

  private async _action(msg: Record<string, unknown>): Promise<void> {
    if (!this.hass) return;
    this._busy = true;
    this._error = "";
    try {
      await this.hass.callWS(msg);
      await this._load();
    } catch (err) {
      this._error = err instanceof Error ? err.message : String(err);
      this._busy = false;
    }
  }

  private async _toggleOption(key: string, value: boolean): Promise<void> {
    await this._action({ type: "ha_sentinel/update_options", options: { [key]: value } });
  }

  private _renderDraft(d: PendingDraft) {
    return html`
      <div class="card">
        <strong>${d.title}</strong>
        <div class="meta">${d.repo} · ${d.severity} · ${d.occurrences}x · ${d.last_seen}</div>
        <pre>${d.body_preview}</pre>
        <div class="row">
          <button @click=${() => navigator.clipboard?.writeText(d.body_preview)}>Copy Markdown</button>
          <button class="danger" @click=${() => this._action({ type: "ha_sentinel/dismiss_draft", draft_id: d.draft_id })}>Dismiss (+ Learn)</button>
          <button class="primary" @click=${() => this._action({ type: "ha_sentinel/approve_draft", draft_id: d.draft_id })}>Submit to GitHub</button>
        </div>
      </div>
    `;
  }

  private _renderEcosystemTab() {
    const counts = Object.entries(this._snap?.classification_counts ?? {});
    const hints: LocalHint[] = this._snap?.local_hints ?? [];
    const pairs: EcosystemPair[] = this._snap?.ecosystem_pairs ?? [];
    return html`
      <div class="list">
        <div class="card">
          <h3>Root-Cause Classification Breakdown</h3>
          ${counts.length
            ? html`<div class="grid2">${counts.map(([k, v]) => html`<div class="stat"><div class="v">${v}</div><div class="k">${k}</div></div>`)}</div>`
            : html`<div class="meta">No classified events recorded yet.</div>`}
        </div>
        <div class="card">
          <h3>Correlated Integration & Add-on Ecosystem Pairs</h3>
          ${pairs.length
            ? pairs.map(
                (p) => html`<div class="meta"><strong>${p.integration_name}</strong> (v${p.integration_version}) ↔ ${p.companions.map((c) => `${c.name} (v${c.version})`).join(", ")}</div>`
              )
            : html`<div class="meta">No paired Integration + Supervisor Add-on services detected.</div>`}
        </div>
        <div class="card">
          <h3>Actionable Local Instance Hints</h3>
          ${hints.length
            ? hints.map((h) => html`<div class="meta"><span class="badge">${h.category}</span> <strong>${h.target_key}</strong>: ${h.hint}</div>`)
            : html`<div class="meta">No local instance issues detected.</div>`}
        </div>
      </div>
    `;
  }

  private _renderFinding(f: SecurityFinding) {
    return html`
      <div class="card">
        <div>
          <span class="badge sev-${f.severity}">${f.severity}</span>
          <strong>${f.title}</strong>
        </div>
        <div class="meta">${f.integration_name} (${f.domain}) · source: ${f.source}${f.repo ? ` · ${f.repo}` : ""}</div>
        <div>${f.summary}</div>
        ${f.advisory_url ? html`<div class="meta"><a href=${f.advisory_url} target="_blank" rel="noopener">View Advisory / Release</a></div>` : ""}
      </div>
    `;
  }

  private _renderRulesTab() {
    const o = this._snap?.options;
    const rules: LearnedRule[] = this._snap?.learned_rules ?? [];
    return html`
      <div class="list">
        <div class="card">
          <div class="toggle"><span>Dry-run mode (never submit to GitHub)</span><input type="checkbox" .checked=${Boolean(o?.dry_run)} @change=${(e: Event) => this._toggleOption("dry_run", (e.target as HTMLInputElement).checked)} /></div>
          <div class="toggle"><span>Require approval before submitting</span><input type="checkbox" .checked=${Boolean(o?.require_approval)} @change=${(e: Event) => this._toggleOption("require_approval", (e.target as HTMLInputElement).checked)} /></div>
          <div class="toggle"><span>Strict secret entropy guard</span><input type="checkbox" .checked=${Boolean(o?.strict_entropy_guard)} @change=${(e: Event) => this._toggleOption("strict_entropy_guard", (e.target as HTMLInputElement).checked)} /></div>
          <div class="toggle"><span>Enable dynamic security analysis (OSV / GHSA)</span><input type="checkbox" .checked=${o?.security_scan_enabled !== false} @change=${(e: Event) => this._toggleOption("security_scan_enabled", (e.target as HTMLInputElement).checked)} /></div>
          <div class="toggle"><span>Show panel in sidebar</span><input type="checkbox" .checked=${o?.sidebar_panel !== false} @change=${(e: Event) => this._toggleOption("sidebar_panel", (e.target as HTMLInputElement).checked)} /></div>
          <div class="row" style="margin-top:12px">
            <button @click=${() => this._action({ type: "ha_sentinel/clear_cooldowns" })}>Clear All Cooldowns</button>
            <button @click=${() => this._action({ type: "ha_sentinel/reset_learning" })}>Reset Learned Rules</button>
          </div>
        </div>
        <div class="card">
          <h3>Adaptive Learned Rules (${rules.length})</h3>
          ${rules.length
            ? rules.map(
                (r) => html`
                  <div class="toggle">
                    <div>
                      <span class="badge">${r.suppressed ? "suppressed" : "tracking"}</span>
                      <strong>${r.target_key}</strong> · ${r.sample_message}
                      <div class="meta">dismissals: ${r.dismissals}, invalid_closes: ${r.invalid_closes}</div>
                    </div>
                    <button class="danger" @click=${() => this._action({ type: "ha_sentinel/delete_learned_rule", signature: r.signature })}>Delete</button>
                  </div>
                `
              )
            : html`<div class="meta">No adaptive rules learned yet. Dismissing drafts or closing issues as not_planned teaches HA Sentinel automatically.</div>`}
        </div>
      </div>
    `;
  }

  protected render() {
    const s = this._snap?.stats;
    const findings = this._snap?.security_findings ?? [];
    const navItems: Array<HaNavItem<"triage" | "report" | "ecosystem" | "security" | "rules">> = [
      { id: "triage", label: `Triage (${this._snap?.drafts.length ?? 0})`, shortLabel: `Triage (${this._snap?.drafts.length ?? 0})`, icon: svg`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M19 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V5a2 2 0 0 0-2-2zm0 16H5v-3h3.56c.69 1.19 1.97 2 3.45 2s2.75-.81 3.45-2H19v3z"/></svg>` },
      { id: "report", label: "Report Issue", shortLabel: "Report", icon: svg`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M14 2H6c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V8l-6-6zm-1 14h-2v-2h2v2zm0-4h-2V7h2v5zm1-7V3.5L18.5 8H14z"/></svg>` },
      { id: "ecosystem", label: "Diagnostics & Ecosystem", shortLabel: "Ecosystem", icon: svg`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 17.93c-3.95-.49-7-3.85-7-7.93 0-.62.08-1.21.21-1.79L9 15v1c0 1.1.9 2 2 2v1.93zm6.9-2.54c-.26-.81-1-1.39-1.9-1.39h-1v-3c0-.55-.45-1-1-1H8v-2h2c.55 0 1-.45 1-1V7h2c1.1 0 2-.9 2-2v-.41c2.93 1.19 5 4.06 5 7.41 0 2.08-.8 3.97-2.1 5.39z"/></svg>` },
      { id: "security", label: `Security (${findings.length})`, shortLabel: `Security (${findings.length})`, icon: svg`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M12 1L3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4z"/></svg>` },
      { id: "rules", label: "Rules & Learning", shortLabel: "Rules", icon: svg`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M3 17v2h6v-2H3zM3 5v2h10V5H3zm10 16v-2h8v-2h-8v-2h-2v6h2zM7 9v2H3v2h4v2h2V9H7zm14 4v-2H11v2h10zm-6-4h2V7h4V5h-4V3h-2v6z"/></svg>` },
    ];
    const icon = svg`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M12 1L3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4zm-1 14l-3.5-3.5 1.41-1.41L11 12.17l4.59-4.58L17 9l-6 6z"/></svg>`;
    const actions = html`
      <button class="ha-icon-btn" title="Security Scan" aria-label="Security Scan" ?disabled=${this._busy}
        @click=${() => this._action({ type: "ha_sentinel/run_security_scan" })}>
        <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2L4 5v6.09c0 5.05 3.41 9.76 8 10.91 4.59-1.15 8-5.86 8-10.91V5l-8-3zm0 11h-2V7h2v6zm0 4h-2v-2h2v2z"/></svg>
      </button>
      <button class="ha-icon-btn" title="Re-scan" aria-label="Re-scan" ?disabled=${this._busy}
        @click=${() => this._action({ type: "ha_sentinel/scan_now" })}>
        <svg class=${this._busy ? "ha-spin" : ""} width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M17.65 6.35A7.958 7.958 0 0 0 12 4c-4.42 0-7.99 3.58-7.99 8s3.57 8 7.99 8c3.73 0 6.84-2.55 7.73-6h-2.08A5.99 5.99 0 0 1 12 18c-3.31 0-6-2.69-6-6s2.69-6 6-6c1.66 0 3.14.69 4.22 1.78L13 11h7V4l-2.35 2.35z"/></svg>
      </button>
    `;
    return html`
      ${renderHaTopBar({ host: this, title: "HA Sentinel", icon, actions })}
      ${renderHaNav(navItems, this._tab, (id) => (this._tab = id), "HA Sentinel sections")}
      <div class="ha-content">
        <div class="sub">
          Instance: <code>${this._snap?.instance_id || "..."}</code> ·
          Profiles: ${(this._snap?.profiles ?? []).join(", ") || "default"}
        </div>
        ${this._error ? html`<div class="err">${this._error}</div>` : ""}
        <div class="stats">
          <div class="stat"><div class="v">${s?.pending_drafts ?? 0}</div><div class="k">Pending Drafts</div></div>
          <div class="stat"><div class="v">${s?.submitted ?? 0}</div><div class="k">Submitted</div></div>
          <div class="stat"><div class="v">${s?.suppressed ?? 0}</div><div class="k">Suppressed</div></div>
          <div class="stat"><div class="v">${s?.security_findings ?? 0}</div><div class="k">Security Findings</div></div>
          <div class="stat"><div class="v">${s?.analytics_reports ?? 0}</div><div class="k">Analytics Reports</div></div>
        </div>
        ${!this._snap && this._busy
          ? html`<div class="card"><div class="ha-skeleton" style="width:100%;height:120px"></div></div>`
          : this._tab === "triage"
            ? html`<div class="list">${this._snap?.drafts.length ? this._snap.drafts.map((d) => this._renderDraft(d)) : html`<div class="card">No pending issue drafts.</div>`}</div>`
            : this._tab === "report"
              ? html`<ha-sentinel-report-tab .hass=${this.hass} .targets=${this._snap?.targets ?? []} .dryRun=${Boolean(this._snap?.options.dry_run)} @issue-submitted=${() => this._load()}></ha-sentinel-report-tab>`
              : this._tab === "ecosystem"
              ? this._renderEcosystemTab()
              : this._tab === "security"
                ? html`<div class="list">${findings.length ? findings.map((f) => this._renderFinding(f)) : html`<div class="card">No custom integration security or compatibility findings detected.</div>`}</div>`
                : this._renderRulesTab()}
      </div>
    `;
  }
}
