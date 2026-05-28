"""Build read-only evidence v2 preview from persisted scientific_evidence output."""

from __future__ import annotations

from typing import Any

from app.agents.constants import AGENT_EVIDENCE
from app.scoring.evidence_v2 import compute_evidence_score_v2
from app.schemas.evidence_v2_preview_api import (
    EvidenceV2PreviewIngredient,
    EvidenceV2PreviewResponse,
    PREVIEW_DISCLAIMER,
)
from app.scoring.weights import SCORING_RUBRIC_VERSION


def _ingredient_ids_from_evidence_output(output: dict[str, Any]) -> list[str]:
    ids: set[str] = set()
    for profile in output.get("evidence_profiles", []):
        iid = profile.get("ingredient_id")
        if iid:
            ids.add(iid)
    for assessment in output.get("evidence_quality_assessments", []):
        iid = assessment.get("ingredient_id")
        if iid:
            ids.add(iid)
    for obs in output.get("grounded_observations", []):
        iid = obs.get("ingredient_id")
        if iid:
            ids.add(iid)
    return sorted(ids)


def _ingredient_name(
    ingredient_id: str,
    assessments: list[dict[str, Any]],
    profiles: list[dict[str, Any]],
) -> str | None:
    for a in assessments:
        if a.get("ingredient_id") == ingredient_id and a.get("ingredient_name"):
            return a["ingredient_name"]
    return None


def build_evidence_v2_preview(run_id: str, agent_output: dict[str, Any] | None) -> EvidenceV2PreviewResponse:
    """Compute preview from persisted agent JSON only — no retrieval or DB writes."""
    if agent_output is None:
        return EvidenceV2PreviewResponse(
            run_id=run_id,
            enabled=True,
            preview_only=True,
            affects_ranking=False,
            affects_total_score=False,
            affects_claims=False,
            scoring_disclaimer=PREVIEW_DISCLAIMER,
            scoring_rubric_version=SCORING_RUBRIC_VERSION,
            ingredients=[],
            unavailable_reason="scientific_evidence_output_missing",
        )

    assessments = list(agent_output.get("evidence_quality_assessments") or [])
    observations = list(agent_output.get("grounded_observations") or [])
    sources = list(agent_output.get("evidence_sources") or [])
    profiles = list(agent_output.get("evidence_profiles") or [])

    if not assessments and not profiles:
        return EvidenceV2PreviewResponse(
            run_id=run_id,
            enabled=True,
            preview_only=True,
            affects_ranking=False,
            affects_total_score=False,
            affects_claims=False,
            scoring_disclaimer=PREVIEW_DISCLAIMER,
            scoring_rubric_version=SCORING_RUBRIC_VERSION,
            ingredients=[],
            unavailable_reason="evidence_quality_assessments_missing",
        )

    ingredient_ids = _ingredient_ids_from_evidence_output(agent_output)
    ingredients: list[EvidenceV2PreviewIngredient] = []

    for iid in ingredient_ids:
        result = compute_evidence_score_v2(
            iid,
            evidence_quality_assessments=assessments,
            grounded_observations=observations,
            evidence_sources=sources,
        )
        ingredients.append(
            EvidenceV2PreviewIngredient(
                ingredient_id=iid,
                ingredient_name=_ingredient_name(iid, assessments, profiles),
                evidence_score_v2=result.evidence_score_v2,
                band=str(result.band),
                display=result.display,
                claim_blocked=result.claim_blocked,
                claim_review_required=result.claim_review_required,
                claim_block_reason=result.claim_block_reason,
                strong_human_gates_passed=result.strong_human_gates_passed,
                strong_human_gate_failures=list(result.strong_human_gate_failures),
                mock_source_ids=list(result.mock_source_ids),
                real_source_ids=list(result.real_source_ids),
                excluded_source_ids=list(result.excluded_source_ids),
                uncertainty_flags=list(result.uncertainty_flags),
                rationale=list(result.rationale),
            )
        )

    return EvidenceV2PreviewResponse(
        run_id=run_id,
        enabled=True,
        preview_only=True,
        affects_ranking=False,
        affects_total_score=False,
        affects_claims=False,
        scoring_disclaimer=PREVIEW_DISCLAIMER,
        scoring_rubric_version=SCORING_RUBRIC_VERSION,
        ingredients=ingredients,
        unavailable_reason=None,
    )


def scientific_evidence_agent_name() -> str:
    return AGENT_EVIDENCE
