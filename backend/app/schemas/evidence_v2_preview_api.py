"""API response models for evidence v2 shadow preview (Phase 13)."""

from pydantic import BaseModel, Field

from app.schemas.evidence_score_v2 import EVIDENCE_SCORING_VERSION

PREVIEW_DISCLAIMER = (
    "Preview only — does not affect total_score or ranking. "
    "Not medical, legal, or regulatory advice. Not a customer-facing claim."
)


class EvidenceV2PreviewIngredient(BaseModel):
    ingredient_id: str
    ingredient_name: str | None = None
    evidence_score_v2: float | None = None
    band: str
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


class EvidenceV2PreviewResponse(BaseModel):
    run_id: str
    enabled: bool = True
    preview_only: bool = True
    affects_ranking: bool = False
    affects_total_score: bool = False
    affects_claims: bool = False
    evidence_scoring_version: str = EVIDENCE_SCORING_VERSION
    scoring_rubric_version: str = "canonical_v1"
    scoring_disclaimer: str = PREVIEW_DISCLAIMER
    ingredients: list[EvidenceV2PreviewIngredient] = Field(default_factory=list)
    unavailable_reason: str | None = None
