import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { ClaimSafetyBadge } from "@/components/ClaimSafetyBadge";

describe("ClaimSafetyBadge", () => {
  it.each([
    ["mock_demo", /mock demo/i],
    ["metadata_only", /metadata only/i],
    ["safe_structure_function", /safe structure function/i],
    ["cautious_support", /cautious support/i],
    ["prohibited_claim", /prohibited claim/i],
  ])("renders label for %s", (level, pattern) => {
    render(<ClaimSafetyBadge level={level} compact />);
    expect(screen.getByText(pattern)).toBeInTheDocument();
  });

  it("shows prohibited claim warning text when not compact", () => {
    render(<ClaimSafetyBadge level="prohibited_claim" />);
    expect(screen.getByText(/unsafe claim language detected/i)).toBeInTheDocument();
  });

  it("shows metadata warning when not compact", () => {
    render(<ClaimSafetyBadge level="metadata_only" />);
    expect(screen.getByText(/not proof of efficacy/i)).toBeInTheDocument();
  });
});
