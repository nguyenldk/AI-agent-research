import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import EvidencePage from "@/app/runs/[runId]/evidence/page";
import RankedPage from "@/app/runs/[runId]/ranked/page";
import { EvidenceV2PreviewPanel } from "@/components/EvidenceV2PreviewPanel";
import { fullEvidenceOutput } from "./fixtures/evidenceOutput";

const getScientificEvidence = vi.fn();
const getEvidenceV2Preview = vi.fn();
const getRanked = vi.fn();

vi.mock("@/lib/evidenceV2Preview", () => ({
  isEvidenceV2PreviewEnabled: vi.fn(() => false),
}));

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
  getEvidenceV2Preview: (...args: unknown[]) => getEvidenceV2Preview(...args),
  getRanked: (...args: unknown[]) => getRanked(...args),
}));

describe("Evidence v2 preview UI", () => {
  beforeEach(() => {
    getScientificEvidence.mockReset();
    getEvidenceV2Preview.mockReset();
    getRanked.mockReset();
    getScientificEvidence.mockResolvedValue({
      run_id: "r1",
      agent_name: "scientific_evidence",
      output: fullEvidenceOutput,
    });
  });

  it("hides v2 preview panel when frontend flag is off", async () => {
    const { isEvidenceV2PreviewEnabled } = await import("@/lib/evidenceV2Preview");
    vi.mocked(isEvidenceV2PreviewEnabled).mockReturnValue(false);
    render(<EvidencePage params={Promise.resolve({ runId: "r1" })} />);
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /scientific evidence/i })).toBeInTheDocument();
    });
    expect(screen.queryByText(/Evidence v2 preview \(internal\)/i)).not.toBeInTheDocument();
  });

  it("shows internal preview panel when enabled", async () => {
    const { isEvidenceV2PreviewEnabled } = await import("@/lib/evidenceV2Preview");
    vi.mocked(isEvidenceV2PreviewEnabled).mockReturnValue(true);
    render(<EvidencePage params={Promise.resolve({ runId: "r1" })} />);
    await waitFor(() => {
      expect(screen.getByText(/Evidence v2 preview \(internal\)/i)).toBeInTheDocument();
    });
  });

  it("preview copy states it does not affect ranking", async () => {
    getEvidenceV2Preview.mockResolvedValue({
      run_id: "r1",
      enabled: true,
      preview_only: true,
      affects_ranking: false,
      affects_total_score: false,
      affects_claims: false,
      unavailable_reason: null,
      ingredients: [],
      disclaimers: [],
    });
    render(<EvidenceV2PreviewPanel runId="r1" />);
    fireEvent.click(screen.getByRole("button", { name: /Evidence v2 preview/i }));
    await waitFor(() => {
      expect(screen.getByText(/Preview only — does not affect ranking/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Not a customer-facing claim/i)).toBeInTheDocument();
  });

  it("ranked page has no v2 numeric score column", async () => {
    const { isEvidenceV2PreviewEnabled } = await import("@/lib/evidenceV2Preview");
    vi.mocked(isEvidenceV2PreviewEnabled).mockReturnValue(true);
    getRanked.mockResolvedValue({
      run_id: "r1",
      is_mock: true,
      ranked_ingredients: [
        {
          ingredient_id: "ing_a",
          rank: 1,
          name: "Alpha",
          total_score: 80,
          recommendation: "go",
        },
      ],
    });
    render(<RankedPage params={Promise.resolve({ runId: "r1" })} />);
    await waitFor(() => {
      expect(screen.getByRole("columnheader", { name: /^Score$/i })).toBeInTheDocument();
    });
    expect(screen.queryByRole("columnheader", { name: /v2/i })).not.toBeInTheDocument();
    expect(screen.queryByText(/evidence_score_v2/i)).not.toBeInTheDocument();
  });
});
