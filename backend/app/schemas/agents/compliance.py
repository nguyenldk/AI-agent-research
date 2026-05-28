from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import AgentErrorSchema, CitationSchema

TgaRisk = Literal["low", "medium", "high"]
NovelFoodStatus = Literal["not_novel", "possibly_novel", "novel", "unknown"]
ClaimStatus = Literal[
    "permitted",
    "conditional",
    "not_permitted",
    "requires_substantiation",
]


class ProductClassification(BaseModel):
    recommended_category: str
    tga_risk: TgaRisk
    rationale: str


class IngredientCompliance(BaseModel):
    ingredient_id: str
    permitted_in_food: bool
    max_level_notes: str | None = None
    novel_food_status: NovelFoodStatus = "unknown"
    labeling_requirements: list[str] = Field(default_factory=list)


class ClaimReview(BaseModel):
    original_claim: str
    status: ClaimStatus
    recommended_wording: str
    regulatory_basis: str | None = None
    substantiation_requirements: list[str] = Field(default_factory=list)
    citation_ids: list[str] = Field(default_factory=list)


class ComplianceAssessment(BaseModel):
    product_classification: ProductClassification
    ingredient_compliance: list[IngredientCompliance]
    claim_reviews: list[ClaimReview] = Field(default_factory=list)
    mandatory_statements: list[str] = Field(default_factory=list)
    prohibited_claims_detected: list[str] = Field(default_factory=list)


class ComplianceOutput(BaseModel):
    run_id: str
    compliance_assessment: ComplianceAssessment
    confidence_score: float = Field(ge=0, le=1)
    citations: list[CitationSchema] = Field(default_factory=list)
    errors: list[AgentErrorSchema] = Field(default_factory=list)
