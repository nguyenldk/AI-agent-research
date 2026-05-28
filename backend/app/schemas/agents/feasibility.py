from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import AgentErrorSchema, CitationSchema

FeasibilityStatus = Literal["feasible", "challenging", "infeasible"]
TasteImpact = Literal["neutral", "minor", "significant_negative"]
OverallFeasibility = Literal["go", "go_with_reformulation", "no_go"]


class FeasibilityProfile(BaseModel):
    ingredient_id: str
    feasibility_status: FeasibilityStatus
    solubility_notes: str | None = None
    stability_notes: str | None = None
    taste_impact: TasteImpact = "neutral"
    processing_notes: str | None = None
    estimated_cost_contribution_aud: float | None = None


class Incompatibility(BaseModel):
    ingredient_ids: list[str]
    issue: str


class AggregateAssessment(BaseModel):
    total_serve_weight_g: float
    within_serve_size_limit: bool
    estimated_calories_per_serve: float | None = None
    incompatibilities: list[Incompatibility] = Field(default_factory=list)
    recommended_excipients: list[str] = Field(default_factory=list)
    overall_feasibility: OverallFeasibility


class FeasibilityOutput(BaseModel):
    run_id: str
    feasibility_profiles: list[FeasibilityProfile]
    aggregate_assessment: AggregateAssessment
    confidence_score: float = Field(ge=0, le=1)
    citations: list[CitationSchema] = Field(default_factory=list)
    errors: list[AgentErrorSchema] = Field(default_factory=list)
