import { LitElement, css, html } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import type {
  HassLike,
  PendingDraft,
  SecurityFinding,
  SentinelSnapshot,
} from "../../shared/types";

@customElement("ha-sentinel-panel")
export class HaSentinelPanel extends LitElement {
  @property({ attribute: false }) public hass?: HassLike;
  @property({ type: Boolean }) public narrow = false;
  @state() private _tab: "triage" | "security" | "rules" = "triage";
  @state() private _snap?: SentinelSnapshot;
  @state() private _busy = false;
  @state() private _error = "";

  static styles = css`
    :host { display: block; min-height: 100vh; background: var(--primary-background-color); color: var(--primary-text-color); font-family: var(--paper-font-body1_-_font-family, sans-serif); }
    .wrap { max-width: 1080px; margin: 0 auto; padding: 20px; }
    header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 16px; }
    h1 { margin: 0; font-size: 1.4rem; }
    .sub { font-size: 0.82rem; color: var(--secondary-text-color); margin-top: 2px; }
    .tabs { display: flex; gap: 8px; flex-wrap: wrap; }
    button { border: 1px solid var(--divider-color); border-radius: 8px; padding: 7px 13px; cursor: pointer; font: inherit; background: var(--card-background-color); color: var(--primary-text-color); }
    button.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); border-color: transparent; }
    button.danger { background: var(--error-color, #dc2626); color: #fff; border-color: transparent; }
    .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 12px; margin-bottom: 18px; }
    .stat, .card { background: var(--card-background-color); border: 1px solid var(--divider-color); border-radius: 12px; padding: 14px; }
    .stat .v { font-size: 1.5rem; font-weight: 700; color: var(--primary-color); }
    .stat .k { font-size: 0.8rem; color: var(--secondary-text-color); }
    .list { display: flex; flex-direction: column; gap: 12px; }
    .meta { font-size: 0.82rem; color: var(--secondary-text-color); margin: 4px 0 8px; }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.72rem; font-weight: 700; text-transform: uppercase; margin-right: 6px; }
    .sev-critical, .sev-high { background: var(--error-color, #dc2626); color: #fff; }
    .sev-medium { background: var(--warning-color, #f59e0b); color: #111; }
    .sev-low, .sev-info { background: var(--secondary-background-color); color: var(--primary-text-color); }
    pre { white-space: pre-wrap; background: var(--secondary-background-color); padding: 10px; border-radius: 8px; font-size: 0.8rem; max-height: 180px; overflow: auto; }
    .row { display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
    .toggle { display: flex; align-items: center; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid var(--divider-color); }
    .err { color: var(--error-color, #dc2626); margin-bottom: 12px; }
    a { color: var(--primary-color); }
  `;

  protected updated(changed: Map<string, unknown>): void {
    if (changed.has("hass") && this.hass && !this._snap && !this._busy) {
      void this._load();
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
          <button class="danger" @click=${() => this._action({ type: "ha_sentinel/dismiss_draft", draft_id: d.draft_id })}>Dismiss</button>
          <button class="primary" @click=${() => this._action({ type: "ha_sentinel/approve_draft", draft_id: d.draft_id })}>Submit to GitHub</button>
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

  protected render() {
    const s = this._snap?.stats;
    const o = this._snap?.options;
    const findings = this._snap?.security_findings ?? [];
    return html`
      <div class="wrap">
        <header>
          <div>
            <h1>HA Sentinel</h1>
            <div class="sub">
              Instance: <code>${this._snap?.instance_id || "..."}</code> ·
              Profiles: ${(this._snap?.profiles ?? []).join(", ") || "default"}
            </div>
          </div>
          <div class="tabs">
            <button class=${this._tab === "triage" ? "primary" : ""} @click=${() => (this._tab = "triage")}>Triage (${this._snap?.drafts.length ?? 0})</button>
            <button class=${this._tab === "security" ? "primary" : ""} @click=${() => (this._tab = "security")}>Security (${findings.length})</button>
            <button class=${this._tab === "rules" ? "primary" : ""} @click=${() => (this._tab = "rules")}>Rules & Exclusions</button>
            <button @click=${() => this._action({ type: "ha_sentinel/scan_now" })} ?disabled=${this._busy}>Re-scan</button>
            <button @click=${() => this._action({ type: "ha_sentinel/run_security_scan" })} ?disabled=${this._busy}>Security Scan</button>
          </div>
        </header>
        ${this._error ? html`<div class="err">${this._error}</div>` : ""}
        <div class="stats">
          <div class="stat"><div class="v">${s?.pending_drafts ?? 0}</div><div class="k">Pending Drafts</div></div>
          <div class="stat"><div class="v">${s?.submitted ?? 0}</div><div class="k">Submitted</div></div>
          <div class="stat"><div class="v">${s?.suppressed ?? 0}</div><div class="k">Suppressed</div></div>
          <div class="stat"><div class="v">${s?.security_findings ?? 0}</div><div class="k">Security Findings</div></div>
          <div class="stat"><div class="v">${s?.analytics_reports ?? 0}</div><div class="k">Analytics Reports</div></div>
        </div>
        ${this._tab === "triage"
          ? html`<div class="list">${this._snap?.drafts.length ? this._snap.drafts.map((d) => this._renderDraft(d)) : html`<div class="card">No pending issue drafts.</div>`}</div>`
          : this._tab === "security"
            ? html`<div class="list">${findings.length ? findings.map((f) => this._renderFinding(f)) : html`<div class="card">No custom integration security or compatibility findings detected.</div>`}</div>`
            : html`
              <div class="card">
                <div class="toggle"><span>Dry-run mode (never submit to GitHub)</span><input type="checkbox" .checked=${Boolean(o?.dry_run)} @change=${(e: Event) => this._toggleOption("dry_run", (e.target as HTMLInputElement).checked)} /></div>
                <div class="toggle"><span>Require approval before submitting</span><input type="checkbox" .checked=${Boolean(o?.require_approval)} @change=${(e: Event) => this._toggleOption("require_approval", (e.target as HTMLInputElement).checked)} /></div>
                <div class="toggle"><span>Strict secret entropy guard</span><input type="checkbox" .checked=${Boolean(o?.strict_entropy_guard)} @change=${(e: Event) => this._toggleOption("strict_entropy_guard", (e.target as HTMLInputElement).checked)} /></div>
                <div class="toggle"><span>Enable dynamic security analysis (OSV / GHSA)</span><input type="checkbox" .checked=${o?.security_scan_enabled !== false} @change=${(e: Event) => this._toggleOption("security_scan_enabled", (e.target as HTMLInputElement).checked)} /></div>
                <div class="toggle"><span>Show panel in sidebar</span><input type="checkbox" .checked=${o?.sidebar_panel !== false} @change=${(e: Event) => this._toggleOption("sidebar_panel", (e.target as HTMLInputElement).checked)} /></div>
                <div class="row" style="margin-top:12px"><button @click=${() => this._action({ type: "ha_sentinel/clear_cooldowns" })}>Clear All Cooldowns</button></div>
              </div>
            `}
      </div>
    `;
  }
}
