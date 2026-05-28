"""Scientific Evidence Agent — retrieval-grounded mock-safe evidence profiles."""

from __future__ import annotations

from typing import Any

from app.agents.base import BaseAgent
from app.agents.citations import mock_citation
from app.agents.constants import AGENT_EVIDENCE
from app.agents.context import RunContext
from app.agents.evidence_grounding import (
    build_grounded_observations,
    retrieve_for_candidate,
    source_to_citation_dict,
    validate_agent_grounding,
)
from app.agents.evidence_retrieval_summary import build_retrieval_product_summary
from app.agents.evidence_quality import assess_sources_for_ingredient
from app.agents.helpers import evidence_grade_for_category
from app.core.config import Settings
from app.retrieval.schemas import EvidenceSource
from app.schemas.agents.evidence import EvidenceOutput, EvidenceSourceSummary
from app.services.evidence_retrieval_service import EvidenceRetrievalService

RETRIEVAL_LIMIT_PER_INGREDIENT = 5


class ScientificEvidenceAgent(BaseAgent):
    name = AGENT_EVIDENCE
    output_model = EvidenceOutput

    def __init__(
        self,
        retrieval_service: EvidenceRetrievalService | None = None,
    ) -> None:
        self._retrieval_service = retrieval_service

    def _service(self, context: RunContext) -> EvidenceRetrievalService:
        if self._retrieval_service is not None:
            return self._retrieval_service
        cfg = context.config
        settings = Settings(
            retrieval_mode=cfg.get("retrieval_mode", "mock"),
            retrieval_timeout_seconds=float(
                cfg.get("retrieval_timeout_seconds", 15.0),
            ),
        )
        return EvidenceRetrievalService(settings)

    def execute(self, context: RunContext) -> dict:
        service = self._service(context)
        cfg = context.config
        retrieval_mode = cfg.get("retrieval_mode", "mock")

        profiles: list[dict[str, Any]] = []
        all_sources: list[EvidenceSource] = []
        all_observations: list[dict[str, Any]] = []
        all_citations: list[dict[str, Any]] = []
        all_quality_assessments: list[dict[str, Any]] = []
        grounding_errors: list[str] = []
        agent_errors: list[dict[str, Any]] = []
        all_retrieval_errors: list[str] = []

        overall_status: str = "ok"

        for c in context.candidates():
            iid = c["ingredient_id"]
            name = c.get("name", iid)
            grade = evidence_grade_for_category(c.get("category", ""))
            benefits = c.get("mapped_benefits", [])[:3]

            sources, mode, status, source_demo, retrieval_errors = retrieve_for_candidate(
                service,
                name,
                limit=RETRIEVAL_LIMIT_PER_INGREDIENT,
            )
            if retrieval_errors:
                all_retrieval_errors.extend(retrieval_errors)
            if status == "disabled":
                overall_status = "disabled"
            elif source_demo and overall_status != "disabled":
                overall_status = "mock"
            elif status == "error" and overall_status not in ("disabled", "mock"):
                overall_status = "error"

            profile_status = (
                "disabled"
                if status == "disabled"
                else ("mock" if source_demo else status)
            )

            profile_observations = build_grounded_observations(
                ingredient_id=iid,
                ingredient_name=name,
                retrieval_mode=mode,
                retrieval_status=status,
                sources=sources,
                is_demo=source_demo,
            )
            obs_errors = validate_agent_grounding(
                sources,
                profile_observations,
                retrieval_mode=mode,
            )
            grounding_errors.extend(obs_errors)

            for src in sources:
                all_sources.append(src)
                all_citations.append(
                    source_to_citation_dict(src, self.name),
                )

            all_observations.extend(profile_observations)

            quality_assessments = assess_sources_for_ingredient(
                sources,
                ingredient_id=iid,
                ingredient_name=name,
                retrieval_mode=mode,
            )
            all_quality_assessments.extend(quality_assessments)

            profile_limitations: list[str] = []
            if mode == "disabled":
                profile_limitations.append(
                    "Evidence retrieval disabled — grades are heuristic only."
                )
            elif source_demo:
                profile_limitations.append(
                    "Mock/demo retrieval — not live bibliographic evidence."
                )
            else:
                profile_limitations.append(
                    "Live metadata screening only; no full-text efficacy conclusions."
                )
            if retrieval_errors:
                profile_limitations.append(
                    f"Retrieval notes: {'; '.join(retrieval_errors[:3])}"
                )

            benefit_summaries = []
            for b in benefits:
                if mode == "disabled":
                    summary = (
                        "Benefit not assessed — retrieval disabled; "
                        "grade is category heuristic only."
                    )
                elif source_demo:
                    summary = (
                        f"[MOCK/DEMO] Illustrative benefit context for {b!r} "
                        f"using demo retrieval sources (not live PubMed)."
                    )
                else:
                    summary = (
                        f"Conservative benefit context for {b!r} informed by "
                        f"retrieved bibliographic metadata only."
                    )
                benefit_summaries.append(
                    {
                        "benefit": b,
                        "grade": grade,
                        "summary": summary,
                        "human_data": grade in ("A", "B"),
                        "fasting_relevant": True,
                        "key_studies": [
                            {
                                "citation_id": sources[0].source_id,
                                "design": "screening_metadata",
                                "outcome": "not_assessed",
                                "direction": "neutral",
                            }
                        ]
                        if sources
                        else [],
                    }
                )

            profiles.append(
                {
                    "ingredient_id": iid,
                    "overall_grade": grade,
                    "benefit_assessments": benefit_summaries,
                    "limitations": profile_limitations,
                    "evidence_gaps": [
                        "Fasting-window specific RCTs may be limited.",
                        "Automated screening does not replace regulatory substantiation.",
                    ],
                    "retrieval_status": profile_status,
                    "grounded_observations": profile_observations,
                }
            )

        if grounding_errors:
            agent_errors.append(
                {
                    "code": "GROUNDING_VALIDATION",
                    "message": "One or more grounded observations failed validation.",
                    "recoverable": True,
                    "context": {"errors": grounding_errors[:10]},
                }
            )

        if not all_citations:
            all_citations.append(
                mock_citation(
                    "mock:ev:001",
                    "Mock evidence grading methodology",
                    self.name,
                )
            )

        source_summaries = [
            EvidenceSourceSummary(
                source_id=s.source_id,
                source_type=s.source_type,
                title=s.title,
                ingredient_query=s.ingredient_query,
                url=s.url,
                pmid=s.pmid,
                nct_id=s.nct_id,
                citation_text=s.citation_text,
                is_mock=s.is_mock,
            ).model_dump(mode="json")
            for s in _dedupe_sources(all_sources)
        ]

        unique_retrieval_errors = list(dict.fromkeys(all_retrieval_errors))
        product_summary = build_retrieval_product_summary(
            retrieval_mode=retrieval_mode,
            retrieval_status=overall_status,
            sources=_dedupe_sources(all_sources),
            quality_assessments=all_quality_assessments,
            retrieval_errors=unique_retrieval_errors,
        )

        return {
            "run_id": context.run_id,
            "evidence_profiles": profiles,
            "confidence_score": 0.66 if overall_status == "ok" else 0.5,
            "citations": all_citations,
            "errors": agent_errors,
            "retrieval_mode": retrieval_mode,
            "retrieval_status": overall_status,
            "evidence_sources": source_summaries,
            "grounded_observations": all_observations,
            "grounding_errors": grounding_errors,
            "evidence_quality_assessments": all_quality_assessments,
            "retrieval_errors": unique_retrieval_errors,
            "retrieval_product_summary": product_summary.model_dump(mode="json"),
        }


def _dedupe_sources(sources: list[EvidenceSource]) -> list[EvidenceSource]:
    seen: set[str] = set()
    out: list[EvidenceSource] = []
    for s in sources:
        if s.source_id in seen:
            continue
        seen.add(s.source_id)
        out.append(s)
    return out
