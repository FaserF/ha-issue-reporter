import { describe, expect, it } from "vitest";
import "./index";

describe("issue-reporter dashboard elements", () => {
  it("registers custom elements", () => {
    expect(customElements.get("issue-reporter-summary-card")).toBeDefined();
    expect(customElements.get("issue-reporter-badge")).toBeDefined();
  });
});
