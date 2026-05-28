from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.common import AgentErrorSchema

Recommendation = Literal["include", "include_conditional", "hold", "exclude"]
ExclusionReason = Literal[
    "safety",
    "compliance",
    "feasibility",
    "insufficient_evidence",
    "redundant",
]


class DimensionScores(BaseModel):
    evidence: float = Field(ge=0, le=100)
    fasting_relevance: float = Field(ge=0, le=100)
    fasting_fit: float = Field(ge=0, le=100)
    safety: float = Field(ge=0, le=100)
    compliance: float = Field(ge=0, le=100)
    formulation: float = Field(ge=0, le=100)
    consumer_demand: float = Field(ge=0, le=100)


class RankedIngredient(BaseModel):
    rank: int
    ingredient_id: str
    name: str
    composite_score: float = Field(ge=0, le=100)
    dimension_scores: DimensionScores
    recommendation: Recommendation
    rationale: str
    conditions: list[str] = Field(default_factory=list)
    supporting_citation_ids: list[str] = Field(default_factory=list)


class ExcludedIngredient(BaseModel):
    ingredient_id: str
    primary_exclusion_reason: ExclusionReason
    notes: str | None = None


class RankingOutput(BaseModel):
    run_id: str
    ranked_ingredients: list[RankedIngredient]
    excluded_ingredients: list[ExcludedIngredient] = Field(default_factory=list)
    benefit_coverage_matrix: dict[str, list[str]] = Field(default_factory=dict)
    confidence_score: float = Field(ge=0, le=1)
    errors: list[AgentErrorSchema] = Field(default_factory=list)
    weights_used: dict[str, float] | None = None
