import { describe, expect, it, vi } from "vitest";
import "./index";
import type { HaSentinelPanel } from "./index";

describe("ha-sentinel-panel", () => {
  it("renders HA topbar, adaptive nav, and stats", async () => {
    const el = document.createElement("ha-sentinel-panel") as HaSentinelPanel;
    const callWS = vi.fn().mockResolvedValue({
      instance_id: "test-inst",
      profiles: ["default"],
      stats: { pending_drafts: 2, submitted: 5, suppressed: 1, security_findings: 0, analytics_reports: 3 },
      drafts: [],
      security_findings: [],
      ecosystem: [],
      learned_rules: [],
    });
    el.hass = { callWS, callService: vi.fn() };
    document.body.appendChild(el);
    await new Promise((r) => setTimeout(r, 30));
    await el.updateComplete;

    const root = el.shadowRoot!;
    expect(root.querySelector(".ha-topbar-title")?.textContent).toContain("HA Sentinel");
    expect(root.querySelector('button[aria-label="Toggle Home Assistant sidebar"]')).toBeTruthy();
    expect(root.querySelector('button[aria-label="Back to Home Assistant"]')).toBeTruthy();
    expect(root.querySelector(".ha-nav-strip")?.querySelectorAll("button").length).toBe(4);
    expect(root.querySelector(".stat .v")?.textContent).toBe("2");

    el.remove();
  });
});
