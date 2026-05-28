"""Internal result types for evidence_score_v2 (Phase 12 — not wired to ranking)."""

from typing import Literal

from pydantic import BaseModel, Field

EvidenceScoreV2Band = Literal[
    "mock_demo_not_scored",
    "unsafe_prohibited_claim",
    "strong_human_evidence",
    "moderate_human_evidence",
    "weak_indirect_evidence",
    "metadata_only_evidence",
]

EVIDENCE_SCORING_VERSION = "evidence_v2_preview"


class EvidenceScoreV2Result(BaseModel):
    """Deterministic v2 screening result for one ingredient (internal use only)."""

    ingredient_id: str
    evidence_scoring_version: str = EVIDENCE_SCORING_VERSION
    evidence_score_v2: float | None = None
    band: EvidenceScoreV2Band | str
    display: str | None = None
    claim_blocked: bool = False
    claim_review_required: bool = False
    claim_block_reason: str | None = None
    strong_human_gates_passed: bool = False
    strong_human_gate_failures: list[str] = Field(default_factory=list)
    mock_source_ids: list[str] = Field(default_factory=list)
    real_source_ids: list[str] = Field(default_factory=list)
    excluded_source_ids: list[str] = Field(default_factory=list)
    uncertainty_flags: list[str] = Field(default_factory=list)
    rationale: list[str] = Field(default_factory=list)
    mock_audit_contribution_0_1: float | None = Field(
        default=None,
        description="Audit-only mock pool signal; never used as ingredient numeric score.",
    )
