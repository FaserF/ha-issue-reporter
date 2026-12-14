import { describe, expect, it } from "vitest";
import "./index";

describe("ha-sentinel dashboard elements", () => {
  it("registers custom elements", () => {
    expect(customElements.get("ha-sentinel-summary-card")).toBeDefined();
    expect(customElements.get("ha-sentinel-badge")).toBeDefined();
  });
});
