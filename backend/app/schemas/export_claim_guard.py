"""Types for deterministic export/claim guard (Phase 14)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

ClaimClassification = Literal[
    "internal_screening",
    "structure_function_ok",
    "caution_wording",
    "claim_review_required",
    "claim_blocked",
    "prohibited_customer",
]

ViolationSeverity = Literal["error", "review", "warning"]


@dataclass(frozen=True)
class GuardViolation:
    code: str
    message: str
    severity: ViolationSeverity = "error"
    matched_text: str | None = None


@dataclass
class GuardResult:
    passed: bool
    blocked: bool
    review_required: bool
    classification: ClaimClassification
    violations: list[GuardViolation] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    safe_summary: str = ""
    customer_facing_allowed: bool = False
    rationale: list[str] = field(default_factory=list)
    externally_approved: bool = False


@dataclass
class ExportArtifact:
    """Input for guard_export_claims / validate_customer_facing_artifact."""

    text: str = ""
    claims: list[str] = field(default_factory=list)
    ingredient_id: str | None = None
    evidence_score_v2: float | None = None
    evidence_v2_preview: dict[str, Any] | None = None
    claim_safety_levels: list[str] = field(default_factory=list)
    is_mock_evidence: bool = False
    metadata_only_evidence: bool = False
