"""Retrieval product summary for Scientific Evidence Agent output (Phase 19)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.retrieval.schemas import EvidenceSource

SCREENING_DISCLAIMERS = (
    "Evidence retrieval is screening only — not proof of efficacy.",
    "Evidence retrieval does not affect ranking or total_score.",
    "ClinicalTrials.gov registry records are metadata only unless results are reviewed.",
    "Do not use this output for customer-facing claims.",
)


class RetrievalProductSummary(BaseModel):
    """Aggregated retrieval labelling for dashboard (persisted in agent output)."""

    retrieval_mode: str
    retrieval_status: str
    live_source_count: int = 0
    mock_source_count: int = 0
    total_source_count: int = 0
    registry_source_count: int = 0
    metadata_only_assessment_count: int = 0
    has_partial_retrieval: bool = False
    has_empty_retrieval: bool = False
    screening_disclaimers: list[str] = Field(default_factory=list)


def _count_registry_sources(sources: list[EvidenceSource]) -> int:
    return sum(
        1
        for s in sources
        if s.source_type == "clinical_trials" or (s.nct_id and not s.is_mock)
    )


def _count_metadata_only_assessments(assessments: list[dict[str, Any]]) -> int:
    count = 0
    for qa in assessments:
        level = str(qa.get("evidence_level", ""))
        claim = str(qa.get("claim_safety_level", ""))
        flags = qa.get("uncertainty_flags") or []
        if claim == "metadata_only" or level in (
            "registry_record",
            "unknown_or_metadata_only",
        ):
            count += 1
            continue
        if "metadata_only" in flags or "registry_only" in flags:
            count += 1
    return count


def build_retrieval_product_summary(
    *,
    retrieval_mode: str,
    retrieval_status: str,
    sources: list[EvidenceSource],
    quality_assessments: list[dict[str, Any]],
    retrieval_errors: list[str],
) -> RetrievalProductSummary:
    live_count = sum(1 for s in sources if not s.is_mock)
    mock_count = sum(1 for s in sources if s.is_mock)
    unique_errors = list(dict.fromkeys(retrieval_errors))
    has_partial = bool(unique_errors) and live_count > 0
    has_empty = retrieval_status == "error" and live_count == 0 and mock_count == 0

    return RetrievalProductSummary(
        retrieval_mode=retrieval_mode,
        retrieval_status=retrieval_status,
        live_source_count=live_count,
        mock_source_count=mock_count,
        total_source_count=len(sources),
        registry_source_count=_count_registry_sources(sources),
        metadata_only_assessment_count=_count_metadata_only_assessments(quality_assessments),
        has_partial_retrieval=has_partial,
        has_empty_retrieval=has_empty,
        screening_disclaimers=list(SCREENING_DISCLAIMERS),
    )
