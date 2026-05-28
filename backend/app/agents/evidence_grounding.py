"""Scientific evidence grounding, claim guards, and retrieval integration helpers."""

from __future__ import annotations

from typing import Any, Literal

from app.agents.evidence_quality import (
    find_prohibited_claims,
    validate_observation_claim_safety,
)
from app.retrieval.schemas import EvidenceSource, GroundedObservation, validate_grounding
from app.services.evidence_retrieval_service import EvidenceRetrievalService

ObservationType = Literal[
    "efficacy",
    "mechanism",
    "safety",
    "fasting_relevance",
    "formulation_relevance",
    "uncertainty",
]

def validate_statement_safety(statement: str) -> list[str]:
    """Return validation errors for unsafe or prohibited claim wording."""
    errors: list[str] = []
    for hit in find_prohibited_claims(statement):
        errors.append(f"Prohibited claim wording detected: {hit}")
    errors.extend(validate_observation_claim_safety(statement))
    return errors


def validate_agent_grounding(
    sources: list[EvidenceSource],
    observations: list[dict[str, Any]],
    *,
    retrieval_mode: str,
) -> list[str]:
    """
    Validate agent grounded observations against known sources.

    When retrieval is disabled, observations without source_ids are allowed only if
    they are uncertainty / not-assessed statements.
    """
    errors: list[str] = []
    known = {s.source_id for s in sources}
    require_sources = retrieval_mode in ("mock", "live_optional")

    for obs in observations:
        obs_id = obs.get("observation_id", "?")
        statement = obs.get("statement", "")
        source_ids = obs.get("source_ids") or []
        obs_type = obs.get("observation_type", "")

        errors.extend(validate_statement_safety(statement))

        if require_sources:
            if not source_ids:
                if obs_type != "uncertainty":
                    errors.append(
                        f"Observation {obs_id!r} requires source_ids in mode={retrieval_mode!r}."
                    )
                continue
            missing = [sid for sid in source_ids if sid not in known]
            if missing:
                errors.append(
                    f"Observation {obs_id!r} references unknown source_ids: {missing}"
                )
        elif retrieval_mode == "disabled":
            if source_ids:
                errors.append(
                    f"Observation {obs_id!r} must not cite sources when retrieval is disabled."
                )
            if obs_type != "uncertainty":
                errors.append(
                    f"Observation {obs_id!r} must be uncertainty type when retrieval is disabled."
                )

    dossier_obs = [
        GroundedObservation(
            observation_id=str(o.get("observation_id", "")),
            text=str(o.get("statement", "")),
            source_ids=list(o.get("source_ids") or []),
        )
        for o in observations
        if o.get("source_ids")
    ]
    if require_sources and dossier_obs:
        errors.extend(
            validate_grounding(sources, dossier_obs, require_sources=True),
        )
    return errors


def source_to_citation_dict(source: EvidenceSource, source_agent: str) -> dict[str, Any]:
    """Map EvidenceSource to run citation record."""
    return {
        "id": source.source_id,
        "type": "mock" if source.is_mock else "retrieval",
        "title": source.title if source.is_mock else f"[RETRIEVAL] {source.title}",
        "url": source.url,
        "accessed_at": source.retrieved_at.date().isoformat(),
        "excerpt": (source.abstract_or_summary or source.citation_text)[:500],
        "is_mock": source.is_mock,
        "source_agent": source_agent,
    }


def build_grounded_observations(
    *,
    ingredient_id: str,
    ingredient_name: str,
    retrieval_mode: str,
    retrieval_status: str,
    sources: list[EvidenceSource],
    is_demo: bool,
) -> list[dict[str, Any]]:
    """Build conservative, source-linked observations for one ingredient."""
    prefix = f"{ingredient_id}:"
    observations: list[dict[str, Any]] = []

    if retrieval_mode == "disabled" or retrieval_status == "disabled":
        observations.append(
            {
                "observation_id": f"{prefix}not_assessed",
                "ingredient_id": ingredient_id,
                "ingredient_name": ingredient_name,
                "observation_type": "uncertainty",
                "statement": (
                    "Evidence not assessed — retrieval disabled (RETRIEVAL_MODE=disabled)."
                ),
                "source_ids": [],
                "confidence": 0.0,
                "limitations": ["No bibliographic sources retrieved."],
                "is_mock": False,
            }
        )
        return observations

    if not sources:
        observations.append(
            {
                "observation_id": f"{prefix}no_sources",
                "ingredient_id": ingredient_id,
                "ingredient_name": ingredient_name,
                "observation_type": "uncertainty",
                "statement": (
                    f"No bibliographic sources retrieved for {ingredient_name!r} "
                    f"(mode={retrieval_mode})."
                ),
                "source_ids": [],
                "confidence": 0.1,
                "limitations": ["Source list empty; overall grade remains heuristic."],
                "is_mock": is_demo,
            }
        )
        return observations

    source_ids = [s.source_id for s in sources]
    if is_demo:
        observations.append(
            {
                "observation_id": f"{prefix}mock_screening",
                "ingredient_id": ingredient_id,
                "ingredient_name": ingredient_name,
                "observation_type": "fasting_relevance",
                "statement": (
                    f"[MOCK/DEMO] Illustrative screening retrieved {len(sources)} "
                    f"demo source(s) for {ingredient_name!r}; not live literature."
                ),
                "source_ids": source_ids[:3],
                "confidence": 0.5,
                "limitations": ["Mock/demo retrieval only."],
                "is_mock": True,
            }
        )
    else:
        titles = "; ".join(s.title[:80] for s in sources[:2])
        observations.append(
            {
                "observation_id": f"{prefix}source_screening",
                "ingredient_id": ingredient_id,
                "ingredient_name": ingredient_name,
                "observation_type": "fasting_relevance",
                "statement": (
                    f"Bibliographic screening retrieved {len(sources)} source(s) "
                    f"for {ingredient_name!r}. Titles (metadata only): {titles}."
                ),
                "source_ids": source_ids[:3],
                "confidence": 0.55,
                "limitations": [
                    "Metadata-only screening; no automated efficacy or safety conclusions."
                ],
                "is_mock": False,
            }
        )

    observations.append(
        {
            "observation_id": f"{prefix}grade_context",
            "ingredient_id": ingredient_id,
            "ingredient_name": ingredient_name,
            "observation_type": "uncertainty",
            "statement": (
                "Overall evidence grade remains a conservative heuristic and does not "
                "constitute clinical or regulatory substantiation."
            ),
            "source_ids": source_ids[:1],
            "confidence": 0.4,
            "limitations": ["Grades are not derived from automated full-text review."],
            "is_mock": is_demo,
        }
    )
    return observations


def retrieve_for_candidate(
    service: EvidenceRetrievalService,
    ingredient_name: str,
    *,
    limit: int = 5,
) -> tuple[list[EvidenceSource], str, str, bool, list[str]]:
    """Retrieve sources for one ingredient; returns (sources, mode, status, is_demo, errors)."""
    result = service.retrieve_for_ingredient(ingredient_name, limit=limit)
    return (
        result.sources,
        result.retrieval_mode,
        result.status,
        result.is_demo,
        result.errors,
    )
