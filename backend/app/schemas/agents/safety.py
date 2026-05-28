from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import AgentErrorSchema, CitationSchema

SafetyStatus = Literal["acceptable", "caution", "reject"]
PregnancyStatus = Literal["avoid", "consult_hp", "insufficient_data", "not_applicable"]
CombinationSeverity = Literal["info", "warning", "critical"]


class SafetyProfile(BaseModel):
    ingredient_id: str
    safety_status: SafetyStatus
    rationale: str
    proposed_dose_assessment: str | None = None
    ul_or_adi_reference: str | None = None
    contraindications: list[str] = Field(default_factory=list)
    drug_interactions: list[str] = Field(default_factory=list)
    adverse_effects_common: list[str] = Field(default_factory=list)
    allergen_flags: list[str] = Field(default_factory=list)
    pregnancy_lactation: PregnancyStatus = "consult_hp"
    citation_ids: list[str] = Field(default_factory=list)


class CombinationFlag(BaseModel):
    ingredient_ids: list[str]
    severity: CombinationSeverity
    description: str


class SafetyOutput(BaseModel):
    run_id: str
    safety_profiles: list[SafetyProfile]
    combination_flags: list[CombinationFlag] = Field(default_factory=list)
    confidence_score: float = Field(ge=0, le=1)
    citations: list[CitationSchema] = Field(default_factory=list)
    errors: list[AgentErrorSchema] = Field(default_factory=list)
