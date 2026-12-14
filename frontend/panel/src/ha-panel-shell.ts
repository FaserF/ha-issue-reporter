import { css, html, nothing, type TemplateResult } from "lit";

/**
 * Shared Home Assistant Mini-App Shell styles (Spook-grade HA-native parity).
 * Automatically adapts to Home Assistant Light & Dark themes via CSS variables.
 */
export const haPanelShellStyles = css`
  :host {
    display: block;
    min-height: 100vh;
    background: var(--primary-background-color, #111827);
    color: var(--primary-text-color, #f3f4f6);
    font-family: var(
      --paper-font-body1_-_font-family,
      Roboto,
      system-ui,
      -apple-system,
      sans-serif
    );
    -webkit-font-smoothing: antialiased;
    --accent: var(--primary-color, #03a9f4);
    --accent-fg: var(--text-primary-color, #ffffff);
    --surface: var(--ha-card-background, var(--card-background-color, #1c1c1c));
    --surface-2: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
    --border: var(--divider-color, rgba(127, 127, 127, 0.22));
    --muted: var(--secondary-text-color, #9ca3af);
    --pos: var(--success-color, #10b981);
    --neg: var(--error-color, #ef4444);
    --warn: var(--warning-color, #f59e0b);
    --card-radius: var(--ha-card-border-radius, 12px);
  }

  * {
    box-sizing: border-box;
  }

  .ha-topbar {
    position: sticky;
    top: 0;
    z-index: 30;
    height: 56px;
    padding: 0 8px 0 6px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    background: var(--app-header-background-color, var(--surface));
    color: var(--app-header-text-color, var(--primary-text-color));
    border-bottom: 1px solid var(--border);
  }

  .ha-topbar-left,
  .ha-topbar-right {
    display: flex;
    align-items: center;
    gap: 4px;
    min-width: 0;
  }

  .ha-topbar-title-wrap {
    display: flex;
    align-items: center;
    gap: 8px;
    min-width: 0;
    margin-left: 2px;
  }

  .ha-topbar-icon {
    width: 28px;
    height: 28px;
    border-radius: 8px;
    display: grid;
    place-items: center;
    flex-shrink: 0;
    background: color-mix(in srgb, var(--accent) 16%, transparent);
    color: var(--accent);
  }

  .ha-topbar-title {
    margin: 0;
    font-size: 1.05rem;
    font-weight: 600;
    letter-spacing: -0.01em;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .ha-icon-btn {
    position: relative;
    width: 40px;
    height: 40px;
    padding: 0;
    border: none;
    border-radius: 50%;
    background: transparent;
    color: var(--app-header-text-color, var(--primary-text-color));
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    flex-shrink: 0;
    transition: background 0.15s ease;
  }

  .ha-icon-btn:hover:not(:disabled) {
    background: var(--surface-2);
  }

  .ha-icon-btn.active {
    color: var(--accent);
    background: color-mix(in srgb, var(--accent) 14%, transparent);
  }

  .ha-icon-btn:disabled {
    opacity: 0.45;
    cursor: not-allowed;
  }

  .ha-badge-dot {
    position: absolute;
    top: 7px;
    right: 7px;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--accent);
    border: 2px solid var(--app-header-background-color, var(--surface));
  }

  @keyframes ha-spin {
    to {
      transform: rotate(360deg);
    }
  }

  .ha-spin {
    animation: ha-spin 0.9s linear infinite;
  }

  /* Adaptive Navigation: fixed bottom bar on mobile (<640px), sticky top strip on >=640px */
  .ha-nav-strip {
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 35;
    display: flex;
    align-items: stretch;
    justify-content: space-around;
    gap: 2px;
    padding: 4px 4px calc(4px + env(safe-area-inset-bottom, 0px));
    background: var(--surface);
    border-top: 1px solid var(--border);
    box-shadow: 0 -2px 10px rgba(0, 0, 0, 0.08);
  }

  .ha-nav-strip button {
    flex: 1 1 0;
    min-width: 0;
    border: none;
    border-radius: 10px;
    padding: 5px 4px;
    background: transparent;
    color: var(--muted);
    font: inherit;
    font-size: 0.68rem;
    font-weight: 500;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 2px;
    cursor: pointer;
    transition: background 0.15s ease, color 0.15s ease;
  }

  .ha-nav-strip button .ha-nav-label {
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .ha-nav-strip button:hover {
    color: var(--primary-text-color);
    background: var(--surface-2);
  }

  .ha-nav-strip button.active {
    background: color-mix(in srgb, var(--accent) 14%, transparent);
    color: var(--accent);
    font-weight: 600;
  }

  .ha-content {
    max-width: 1240px;
    margin: 0 auto;
    padding: 12px 12px calc(82px + env(safe-area-inset-bottom, 0px));
  }

  .ha-kpi-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 12px;
  }

  .ha-desktop-only {
    display: none;
  }

  .ha-mobile-only {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .ha-mobile-row {
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
  }

  @keyframes ha-shimmer {
    0% {
      background-position: -200% 0;
    }
    100% {
      background-position: 200% 0;
    }
  }

  .ha-skeleton {
    border-radius: 10px;
    background: linear-gradient(
      90deg,
      var(--surface-2) 25%,
      color-mix(in srgb, var(--muted) 18%, transparent) 50%,
      var(--surface-2) 75%
    );
    background-size: 200% 100%;
    animation: ha-shimmer 1.3s ease-in-out infinite;
  }

  .ha-toast {
    position: fixed;
    left: 12px;
    right: 12px;
    bottom: calc(74px + env(safe-area-inset-bottom, 0px));
    z-index: 40;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 10px 14px;
    border-radius: 10px;
    background: var(--surface);
    color: var(--primary-text-color);
    border: 1px solid var(--border);
    border-left: 4px solid var(--accent);
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.22);
    font-size: 0.85rem;
  }

  .ha-toast.ok {
    border-left-color: var(--pos);
  }

  .ha-toast.err {
    border-left-color: var(--neg);
  }

  @media (min-width: 640px) {
    .ha-nav-strip {
      position: sticky;
      top: 56px;
      bottom: auto;
      z-index: 20;
      justify-content: flex-start;
      gap: 6px;
      padding: 6px 20px;
      border-top: none;
      border-bottom: 1px solid var(--border);
      box-shadow: none;
      overflow-x: auto;
      scrollbar-width: none;
    }
    .ha-nav-strip::-webkit-scrollbar {
      display: none;
    }
    .ha-nav-strip button {
      flex: 0 0 auto;
      flex-direction: row;
      gap: 6px;
      border-radius: 999px;
      padding: 6px 14px;
      font-size: 0.84rem;
    }
    .ha-content {
      padding: 18px 20px 48px;
    }
    .ha-kpi-grid {
      grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
      gap: 12px;
    }
    .ha-desktop-only {
      display: block;
    }
    .ha-mobile-only {
      display: none;
    }
    .ha-toast {
      left: auto;
      right: 20px;
      bottom: 20px;
      max-width: 420px;
    }
  }
`;

/** Open or close the Home Assistant sidebar from inside an iframe or custom panel. */
export function toggleHaSidebar(host: HTMLElement): void {
  host.dispatchEvent(
    new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }),
  );
  try {
    const parentDoc = window.parent?.document;
    const ha = parentDoc?.querySelector("home-assistant");
    ha?.dispatchEvent(
      new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }),
    );
  } catch {
    // Cross-origin or sandboxed iframe fallback
  }
}

/** Return to the previous Home Assistant view (or root dashboard on mobile/Ingress). */
export function navigateBackToHa(): void {
  try {
    if (window.parent && window.parent !== window) {
      if (window.parent.history.length > 1) {
        window.parent.history.back();
        return;
      }
      window.parent.location.assign("/");
      return;
    }
  } catch {
    // Cross-origin fallback
  }
  if (window.history.length > 1) {
    window.history.back();
  } else {
    window.location.assign("/");
  }
}

export interface HaTopBarOptions {
  host: HTMLElement;
  title: string;
  icon: TemplateResult;
  actions?: TemplateResult;
  showSidebarToggle?: boolean;
  showBack?: boolean;
}

/** Render a compact 56px HA-native sticky top app bar with sidebar & back navigation. */
export function renderHaTopBar(opts: HaTopBarOptions): TemplateResult {
  const showMenu = opts.showSidebarToggle ?? true;
  const showBack = opts.showBack ?? true;
  return html`
    <header class="ha-topbar">
      <div class="ha-topbar-left">
        ${showMenu
          ? html`
              <button
                class="ha-icon-btn"
                title="Toggle Home Assistant sidebar"
                aria-label="Toggle Home Assistant sidebar"
                @click=${() => toggleHaSidebar(opts.host)}
              >
                <svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                  <path d="M3 6h18v2H3V6zm0 5h18v2H3v-2zm0 5h18v2H3v-2z" />
                </svg>
              </button>
            `
          : nothing}
        ${showBack
          ? html`
              <button
                class="ha-icon-btn"
                title="Back to Home Assistant"
                aria-label="Back to Home Assistant"
                @click=${() => navigateBackToHa()}
              >
                <svg width="21" height="21" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                  <path d="M20 11H7.83l5.59-5.59L12 4l-8 8 8 8 1.41-1.41L7.83 13H20v-2z" />
                </svg>
              </button>
            `
          : nothing}
        <div class="ha-topbar-title-wrap">
          <div class="ha-topbar-icon" aria-hidden="true">${opts.icon}</div>
          <h1 class="ha-topbar-title">${opts.title}</h1>
        </div>
      </div>
      <div class="ha-topbar-right">${opts.actions ?? nothing}</div>
    </header>
  `;
}

export interface HaNavItem<T extends string = string> {
  id: T;
  label: string;
  shortLabel?: string;
  icon?: TemplateResult;
}

/** Render adaptive navigation: mobile bottom bar (<640px) + desktop top tab strip. */
export function renderHaNav<T extends string>(
  items: ReadonlyArray<HaNavItem<T>>,
  activeId: T,
  onSelect: (id: T) => void,
  ariaLabel = "Panel sections",
): TemplateResult {
  return html`
    <nav class="ha-nav-strip" aria-label=${ariaLabel}>
      ${items.map(
        (item) => html`
          <button
            class=${activeId === item.id ? "active" : ""}
            aria-current=${activeId === item.id ? "page" : "false"}
            @click=${() => onSelect(item.id)}
          >
            ${item.icon ?? nothing}
            <span class="ha-nav-label">${item.shortLabel ?? item.label}</span>
          </button>
        `,
      )}
    </nav>
  `;
}
