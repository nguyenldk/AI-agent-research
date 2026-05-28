"""Orchestrate evidence retrieval across adapters and retrieval modes."""

from __future__ import annotations

import urllib.error

from app.core.config import Settings
from app.retrieval.clinical_trials import ClinicalTrialsRetriever
from app.retrieval.mock_sources import MockEvidenceRetriever
from app.retrieval.pubmed import PubMedRetriever
from app.retrieval.schemas import (
    EvidenceRetrievalResult,
    EvidenceSource,
    GroundedObservation,
    ScientificEvidenceDossier,
    utc_now,
    validate_grounding,
)


class EvidenceRetrievalService:
    """Retrieve normalized evidence sources for an ingredient name."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        timeout = settings.retrieval_timeout_seconds
        self._mock = MockEvidenceRetriever()
        self._pubmed = PubMedRetriever(timeout_seconds=timeout)
        self._clinical_trials = ClinicalTrialsRetriever(timeout_seconds=timeout)

    def retrieve_for_ingredient(
        self,
        ingredient_query: str,
        *,
        limit: int = 10,
    ) -> EvidenceRetrievalResult:
        query = ingredient_query.strip()
        if not query:
            return EvidenceRetrievalResult(
                ingredient_query=ingredient_query,
                retrieval_mode=self.settings.retrieval_mode,
                is_demo=True,
                status="error",
                message="Ingredient query is required.",
                errors=["empty_ingredient_query"],
            )

        mode = self.settings.retrieval_mode
        if mode == "disabled":
            return self._disabled_result(query)
        if mode == "mock":
            return self._mock_result(query, limit=limit)
        if mode == "live_optional":
            return self._live_result(query, limit=limit)
        return EvidenceRetrievalResult(
            ingredient_query=query,
            retrieval_mode=mode,
            is_demo=True,
            status="error",
            message=f"Unknown RETRIEVAL_MODE={mode!r}.",
            errors=[f"invalid_retrieval_mode:{mode}"],
        )

    def _disabled_result(self, query: str) -> EvidenceRetrievalResult:
        dossier = ScientificEvidenceDossier(
            ingredient_query=query,
            retrieval_mode="disabled",
            is_demo=False,
            sources=[],
            observations=[],
            limitations=["Evidence retrieval is disabled (RETRIEVAL_MODE=disabled)."],
        )
        return EvidenceRetrievalResult(
            ingredient_query=query,
            retrieval_mode="disabled",
            is_demo=False,
            status="disabled",
            message="Retrieval disabled — no sources fetched.",
            sources=[],
            dossier=dossier,
        )

    def _mock_result(self, query: str, *, limit: int) -> EvidenceRetrievalResult:
        sources = self._mock.retrieve(query, limit=limit)
        dossier = self._build_dossier(query, "mock", sources, is_demo=True)
        return EvidenceRetrievalResult(
            ingredient_query=query,
            retrieval_mode="mock",
            is_demo=True,
            status="ok",
            message="Mock/demo sources only — not live bibliographic retrieval.",
            sources=sources,
            dossier=dossier,
        )

    def _live_result(self, query: str, *, limit: int) -> EvidenceRetrievalResult:
        per_adapter = max(1, limit // 2)
        sources: list[EvidenceSource] = []
        errors: list[str] = []
        for label, retriever in (
            ("pubmed", self._pubmed),
            ("clinical_trials", self._clinical_trials),
        ):
            try:
                sources.extend(retriever.retrieve(query, limit=per_adapter))
            except urllib.error.URLError as exc:
                errors.append(f"{label}_network_error:{exc.reason}")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{label}_error:{exc}")

        dossier = self._build_dossier(query, "live_optional", sources, is_demo=False)
        grounding_errors = validate_grounding(
            sources,
            dossier.observations,
            require_sources=True,
        )
        errors.extend(grounding_errors)

        status = "ok" if sources else "error"
        message = (
            "Live retrieval attempted (PubMed + ClinicalTrials.gov)."
            if sources
            else "Live retrieval returned no sources."
        )
        return EvidenceRetrievalResult(
            ingredient_query=query,
            retrieval_mode="live_optional",
            is_demo=False,
            status=status,
            message=message,
            sources=sources,
            dossier=dossier,
            errors=errors,
        )

    def _build_dossier(
        self,
        query: str,
        mode: str,
        sources: list[EvidenceSource],
        *,
        is_demo: bool,
    ) -> ScientificEvidenceDossier:
        observations: list[GroundedObservation] = []
        if sources:
            observations.append(
                GroundedObservation(
                    observation_id="screening_summary",
                    text=(
                        f"Retrieved {len(sources)} source(s) for ingredient query "
                        f"{query!r} (mode={mode})."
                    ),
                    source_ids=[s.source_id for s in sources[:3]],
                )
            )
        limitations = []
        if is_demo:
            limitations.append(
                "Mock/demo mode — citations are illustrative and must not be used as medical evidence."
            )
        else:
            limitations.append(
                "Live retrieval provides bibliographic metadata only; no automated claims or grades."
            )
        return ScientificEvidenceDossier(
            ingredient_query=query,
            retrieval_mode=mode,
            is_demo=is_demo,
            sources=sources,
            observations=observations,
            limitations=limitations,
            generated_at=utc_now(),
        )
