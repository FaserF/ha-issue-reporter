import { LitElement, css, html } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import type { HassLike } from "../../shared/types";

@customElement("issue-reporter-summary-card")
export class IssueReporterSummaryCard extends LitElement {
  @property({ attribute: false }) public hass?: HassLike;
  @state() private _config: Record<string, unknown> = {};

  static styles = css`
    ha-card { padding: 16px; display: block; }
    .row { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
    .title { font-weight: 600; font-size: 1.05rem; }
    .metrics { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 12px 0; }
    .metric { background: var(--secondary-background-color); border-radius: 8px; padding: 8px; text-align: center; }
    .val { font-size: 1.2rem; font-weight: 700; color: var(--primary-color); }
    .lbl { font-size: 0.75rem; color: var(--secondary-text-color); }
    .actions { display: flex; gap: 8px; justify-content: flex-end; }
    button { border: none; border-radius: 8px; padding: 6px 12px; cursor: pointer; font: inherit; background: var(--primary-color); color: var(--text-primary-color, #fff); }
    a { text-decoration: none; color: var(--primary-color); font-weight: 500; align-self: center; font-size: 0.85rem; }
  `;

  public setConfig(config: Record<string, unknown>): void {
    this._config = config ?? {};
  }

  private _findEntity(suffix: string): number {
    const states = this.hass?.states ?? {};
    const key = Object.keys(states).find((id) => id.startsWith("sensor.") && id.endsWith(suffix));
    const val = key ? Number(states[key]?.state) : 0;
    return Number.isFinite(val) ? val : 0;
  }

  private async _scan(): Promise<void> {
    await this.hass?.callWS({ type: "issue_reporter/scan_now" });
  }

  protected render() {
    const pending = this._findEntity("_pending_drafts");
    const submitted = this._findEntity("_issues_submitted");
    const suppressed = this._findEntity("_suppressed_events");
    const title = (this._config.title as string) || "Issue Reporter";
    return html`
      <ha-card>
        <div class="row">
          <span class="title">${title}</span>
          <a href="/issue-reporter">Open Triage</a>
        </div>
        <div class="metrics">
          <div class="metric"><div class="val">${pending}</div><div class="lbl">Pending</div></div>
          <div class="metric"><div class="val">${submitted}</div><div class="lbl">Submitted</div></div>
          <div class="metric"><div class="val">${suppressed}</div><div class="lbl">Suppressed</div></div>
        </div>
        <div class="actions">
          <button @click=${this._scan}>Scan Now</button>
        </div>
      </ha-card>
    `;
  }
}

@customElement("issue-reporter-badge")
export class IssueReporterBadge extends LitElement {
  @property({ attribute: false }) public hass?: HassLike;

  static styles = css`
    a { display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px; background: var(--warning-color, #f59e0b); color: #111; font-size: 0.8rem; font-weight: 600; text-decoration: none; }
  `;

  protected render() {
    const states = this.hass?.states ?? {};
    const key = Object.keys(states).find((id) => id.startsWith("sensor.") && id.endsWith("_pending_drafts"));
    const count = key ? Number(states[key]?.state) : 0;
    if (!Number.isFinite(count) || count <= 0) return html``;
    return html`<a href="/issue-reporter">${count} Issue Draft${count === 1 ? "" : "s"}</a>`;
  }
}

if (typeof window !== "undefined") {
  (window as unknown as { customCards?: unknown[] }).customCards ??= [];
  (window as unknown as { customCards: unknown[] }).customCards.push({
  type: "issue-reporter-summary-card",
  name: "Issue Reporter Summary",
    description: "Compact triage summary and one-click scan for Issue Reporter"
  });
}
