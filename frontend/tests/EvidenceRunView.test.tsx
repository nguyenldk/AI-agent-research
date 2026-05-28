import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { EvidenceRunView } from "@/components/EvidenceRunView";
import {
  emptyEvidenceOutput,
  emptyLiveEvidenceOutput,
  fullEvidenceOutput,
  liveOptionalEvidenceOutput,
} from "./fixtures/evidenceOutput";

describe("EvidenceRunView", () => {
  it("renders sources, observations, quality assessments, and grounding errors", () => {
    render(<EvidenceRunView output={fullEvidenceOutput} />);
    expect(screen.getByRole("heading", { name: /evidence sources/i })).toBeInTheDocument();
    expect(screen.getAllByText("mock:pubmed:caffeine:001").length).toBeGreaterThan(0);
    expect(screen.getByRole("heading", { name: /grounded observations/i })).toBeInTheDocument();
    expect(screen.getByText(/Illustrative screening/)).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: /evidence quality assessments/i }),
    ).toBeInTheDocument();
    expect(screen.getByText(/Observation x references unknown source_ids/)).toBeInTheDocument();
  });

  it("handles empty sections", () => {
    render(<EvidenceRunView output={emptyEvidenceOutput} />);
    expect(screen.getByText(/No evidence sources/i)).toBeInTheDocument();
    expect(screen.getByText(/No grounded observations/i)).toBeInTheDocument();
    expect(screen.getByText(/No quality assessments/i)).toBeInTheDocument();
  });

  it("shows metadata-only warning for registry assessments", () => {
    render(<EvidenceRunView output={fullEvidenceOutput} />);
    expect(screen.getAllByText(/not proof of efficacy/i).length).toBeGreaterThan(0);
  });

  it("shows prohibited claim warning", () => {
    render(<EvidenceRunView output={fullEvidenceOutput} />);
    expect(screen.getByText(/unsafe claim language detected/i)).toBeInTheDocument();
  });

  it("states evidence quality is not used for scoring or ranking", () => {
    render(<EvidenceRunView output={fullEvidenceOutput} />);
    expect(screen.getByTestId("not-scoring-notice")).toHaveTextContent(
      /not used for canonical_v1 scoring or rank order/i,
    );
    expect(screen.getByText(/does not trigger retrieval or change scores/i)).toBeInTheDocument();
  });

  it("shows live_optional retrieval mode badge and disclaimers (RET-009)", () => {
    render(<EvidenceRunView output={liveOptionalEvidenceOutput} />);
    expect(screen.getByTestId("retrieval-mode-badge")).toHaveTextContent("live_optional");
    expect(screen.getByTestId("registry-metadata-warning")).toHaveTextContent(
      /metadata-only/i,
    );
    expect(screen.getByTestId("screening-disclaimers")).toHaveTextContent(
      /does not affect ranking/i,
    );
    expect(screen.getByTestId("retrieval-partial-warning")).toBeInTheDocument();
    expect(screen.getByTestId("retrieval-errors-list")).toBeInTheDocument();
  });

  it("handles failed or empty live retrieval state", () => {
    render(<EvidenceRunView output={emptyLiveEvidenceOutput} />);
    expect(screen.getByTestId("retrieval-empty-warning")).toBeInTheDocument();
    expect(screen.getByTestId("retrieval-mode-badge")).toHaveTextContent("live_optional");
    expect(
      screen.getByText(/No evidence sources \(retrieval may be disabled or failed\)/i),
    ).toBeInTheDocument();
  });

  it("tolerates missing optional nested fields", () => {
    const sparse = {
      ...emptyEvidenceOutput,
      evidence_quality_assessments: [
        {
          assessment_id: "sparse",
          ingredient_id: "x",
          source_id: "s1",
          source_type: "pubmed",
          evidence_level: "unknown_or_metadata_only",
          study_type: "unknown",
          human_relevance: "low",
          fasting_relevance: "low",
          safety_relevance: "low",
          directness: "low",
          confidence_score: 0.2,
          claim_safety_level: "insufficient_evidence",
          is_mock: false,
        },
      ],
    };
    render(<EvidenceRunView output={sparse} />);
    expect(screen.getByText("s1")).toBeInTheDocument();
  });
});
