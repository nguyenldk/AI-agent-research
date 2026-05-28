from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import AgentErrorSchema, CitationSchema

EvidenceGrade = Literal["A", "B", "C", "D", "Insufficient"]
StudyDirection = Literal["positive", "mixed", "negative", "neutral"]
ObservationType = Literal[
    "efficacy",
    "mechanism",
    "safety",
    "fasting_relevance",
    "formulation_relevance",
    "uncertainty",
]
RetrievalStatus = Literal["ok", "disabled", "error", "mock"]

EvidenceLevel = Literal[
    "systematic_review_or_meta_analysis",
    "randomized_controlled_trial",
    "human_clinical_study",
    "observational_human_study",
    "mechanistic_human_evidence",
    "animal_or_in_vitro",
    "registry_record",
    "review_or_background",
    "unknown_or_metadata_only",
    "mock_demo",
]

ClaimSafetyLevel = Literal[
    "safe_structure_function",
    "cautious_support",
    "insufficient_evidence",
    "unsafe_therapeutic_claim",
    "prohibited_claim",
    "metadata_only",
    "mock_demo",
]

StudyType = Literal[
    "systematic_review",
    "meta_analysis",
    "randomized_controlled_trial",
    "clinical_trial",
    "observational",
    "registry_listing",
    "narrative_review",
    "mechanistic",
    "animal_or_in_vitro",
    "unknown",
    "mock_demo",
]


class KeyStudy(BaseModel):
    citation_id: str | None = None
    design: str | None = None
    population: str | None = None
    dose: str | None = None
    outcome: str | None = None
    direction: StudyDirection | None = None


class BenefitAssessment(BaseModel):
    benefit: str
    grade: EvidenceGrade
    summary: str
    human_data: bool = False
    fasting_relevant: bool = False
    key_studies: list[KeyStudy] = Field(default_factory=list)


class GroundedEvidenceObservation(BaseModel):
    """Source-linked scientific observation (Phase 5)."""

    observation_id: str
    ingredient_id: str
    ingredient_name: str | None = None
    observation_type: ObservationType
    statement: str
    source_ids: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    limitations: list[str] = Field(default_factory=list)
    is_mock: bool = False

    @model_validator(mode="after")
    def mock_statements_are_labeled(self) -> "GroundedEvidenceObservation":
        if self.is_mock and "[MOCK/DEMO]" not in self.statement:
            object.__setattr__(
                self,
                "statement",
                f"[MOCK/DEMO] {self.statement}",
            )
        return self


class EvidenceSourceSummary(BaseModel):
    """Serializable subset of retrieval EvidenceSource for agent output."""

    source_id: str
    source_type: str
    title: str
    ingredient_query: str
    url: str | None = None
    pmid: str | None = None
    nct_id: str | None = None
    citation_text: str
    is_mock: bool = False


class EvidenceQualityAssessment(BaseModel):
    """Per-source evidence quality evaluation (Phase 6) — not used in scoring."""

    assessment_id: str
    ingredient_id: str
    ingredient_name: str | None = None
    source_id: str
    source_type: str
    evidence_level: EvidenceLevel
    study_type: StudyType
    human_relevance: str
    fasting_relevance: str
    safety_relevance: str
    directness: str
    confidence_score: float = Field(ge=0, le=1)
    limitations: list[str] = Field(default_factory=list)
    claim_safety_level: ClaimSafetyLevel
    uncertainty_flags: list[str] = Field(default_factory=list)
    is_mock: bool = False


class EvidenceProfile(BaseModel):
    ingredient_id: str
    overall_grade: EvidenceGrade
    benefit_assessments: list[BenefitAssessment]
    limitations: list[str] = Field(default_factory=list)
    evidence_gaps: list[str] = Field(default_factory=list)
    retrieval_status: RetrievalStatus | None = None
    grounded_observations: list[GroundedEvidenceObservation] = Field(default_factory=list)


class RetrievalProductSummarySchema(BaseModel):
    """Phase 19 — persisted retrieval labelling for Evidence dashboard."""

    retrieval_mode: str = "mock"
    retrieval_status: str = "ok"
    live_source_count: int = 0
    mock_source_count: int = 0
    total_source_count: int = 0
    registry_source_count: int = 0
    metadata_only_assessment_count: int = 0
    has_partial_retrieval: bool = False
    has_empty_retrieval: bool = False
    screening_disclaimers: list[str] = Field(default_factory=list)


class EvidenceOutput(BaseModel):
    run_id: str
    evidence_profiles: list[EvidenceProfile]
    confidence_score: float = Field(ge=0, le=1)
    citations: list[CitationSchema] = Field(default_factory=list)
    errors: list[AgentErrorSchema] = Field(default_factory=list)
    retrieval_mode: str = "mock"
    retrieval_status: RetrievalStatus = "ok"
    evidence_sources: list[EvidenceSourceSummary] = Field(default_factory=list)
    grounded_observations: list[GroundedEvidenceObservation] = Field(default_factory=list)
    grounding_errors: list[str] = Field(default_factory=list)
    evidence_quality_assessments: list[EvidenceQualityAssessment] = Field(
        default_factory=list,
    )
    retrieval_errors: list[str] = Field(default_factory=list)
    retrieval_product_summary: RetrievalProductSummarySchema | None = None
