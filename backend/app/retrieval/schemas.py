"""Normalized evidence retrieval schemas and citation grounding."""

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

EvidenceSourceType = Literal[
    "pubmed",
    "clinical_trials",
    "review",
    "guideline",
    "other",
]


class EvidenceSource(BaseModel):
    """Normalized bibliographic / registry record from any adapter."""

    source_id: str
    source_type: EvidenceSourceType
    title: str
    abstract_or_summary: str | None = None
    authors: list[str] = Field(default_factory=list)
    journal_or_registry: str | None = None
    year: int | None = None
    url: str | None = None
    doi: str | None = None
    pmid: str | None = None
    nct_id: str | None = None
    ingredient_query: str
    retrieved_at: datetime
    relevance_score: float | None = Field(default=None, ge=0, le=1)
    evidence_level: str | None = None
    safety_relevance: str | None = None
    fasting_relevance: str | None = None
    citation_text: str
    raw_metadata: dict[str, Any] = Field(default_factory=dict)
    is_mock: bool = False

    @model_validator(mode="after")
    def mock_titles_are_labeled(self) -> "EvidenceSource":
        if self.is_mock and "[MOCK/DEMO]" not in self.title:
            object.__setattr__(self, "title", f"[MOCK/DEMO] {self.title}")
        return self


class GroundedObservation(BaseModel):
    """Traceable observation — must cite source_id values when live retrieval is active."""

    observation_id: str
    text: str
    source_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def has_sources_when_required(self) -> "GroundedObservation":
        return self


class ScientificEvidenceDossier(BaseModel):
    """Improved evidence dossier structure for preview and future agent wiring."""

    ingredient_query: str
    retrieval_mode: str
    is_demo: bool
    sources: list[EvidenceSource] = Field(default_factory=list)
    observations: list[GroundedObservation] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )


class EvidenceRetrievalResult(BaseModel):
    """Service-level retrieval outcome."""

    ingredient_query: str
    retrieval_mode: str
    is_demo: bool
    status: Literal["ok", "disabled", "error"]
    message: str
    sources: list[EvidenceSource] = Field(default_factory=list)
    dossier: ScientificEvidenceDossier | None = None
    errors: list[str] = Field(default_factory=list)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def validate_grounding(
    sources: list[EvidenceSource],
    observations: list[GroundedObservation],
    *,
    require_sources: bool,
) -> list[str]:
    """Return validation errors when observations lack supporting source_ids."""
    if not require_sources:
        return []
    known = {s.source_id for s in sources}
    errors: list[str] = []
    for obs in observations:
        if not obs.source_ids:
            errors.append(f"Observation {obs.observation_id!r} has no source_ids.")
            continue
        missing = [sid for sid in obs.source_ids if sid not in known]
        if missing:
            errors.append(
                f"Observation {obs.observation_id!r} references unknown source_ids: {missing}"
            )
    return errors
