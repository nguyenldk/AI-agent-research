import { describe, expect, it } from "vitest";
import { getClaimSafetyWarning, getEvidenceLevelWarning } from "@/lib/evidenceUx";

describe("evidenceUx helpers", () => {
  it("returns metadata warning for registry levels", () => {
    expect(getEvidenceLevelWarning("registry_record")).toMatch(/not proof of efficacy/i);
  });

  it("returns mock warning for mock_demo claim level", () => {
    expect(getClaimSafetyWarning("mock_demo")).toMatch(/Mock\/demo source/i);
  });

  it("returns prohibited claim warning", () => {
    expect(getClaimSafetyWarning("prohibited_claim")).toMatch(/unsafe claim language/i);
  });
});
