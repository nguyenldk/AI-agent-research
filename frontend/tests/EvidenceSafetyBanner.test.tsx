import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { EvidenceSafetyBanner } from "@/components/EvidenceSafetyBanner";

describe("EvidenceSafetyBanner", () => {
  it("renders mock demo and safety copy", () => {
    render(<EvidenceSafetyBanner />);
    expect(screen.getByText(/\[MOCK\/DEMO OUTPUT\]/)).toBeInTheDocument();
    expect(screen.getByText(/Not medical, legal, or regulatory advice/)).toBeInTheDocument();
    expect(screen.getByText(/screening only/i)).toBeInTheDocument();
    expect(screen.getByText(/affect ranking or total_score/i)).toBeInTheDocument();
  });
});
