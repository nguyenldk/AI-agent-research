import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import EvidencePage from "@/app/runs/[runId]/evidence/page";
import { fullEvidenceOutput } from "./fixtures/evidenceOutput";

const getScientificEvidence = vi.fn();

vi.mock("@/lib/api", () => ({
  ApiError: class ApiError extends Error {
    status: number;
    detail: string;
    constructor(status: number, detail: string) {
      super(detail);
      this.status = status;
      this.detail = detail;
    }
  },
  getScientificEvidence: (...args: unknown[]) => getScientificEvidence(...args),
}));

describe("EvidencePage", () => {
  beforeEach(() => {
    getScientificEvidence.mockReset();
  });

  it("loads and renders evidence output", async () => {
    getScientificEvidence.mockResolvedValue({
      run_id: "r1",
      agent_name: "scientific_evidence",
      output: fullEvidenceOutput,
    });
    render(<EvidencePage params={Promise.resolve({ runId: "r1" })} />);
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /scientific evidence/i })).toBeInTheDocument();
    });
    expect(getScientificEvidence).toHaveBeenCalledWith("r1");
  });

  it("shows API error state", async () => {
    const { ApiError } = await import("@/lib/api");
    getScientificEvidence.mockRejectedValue(new ApiError(404, "Run not found"));
    render(<EvidencePage params={Promise.resolve({ runId: "bad" })} />);
    await waitFor(() => {
      expect(screen.getByText(/Evidence unavailable/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Run not found/i)).toBeInTheDocument();
  });
});
