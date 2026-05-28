from pydantic import BaseModel, Field

from app.schemas.common import AgentErrorSchema, CitationSchema


class FormulaIngredient(BaseModel):
    ingredient_id: str
    name: str
    mg_per_serve: float
    function: str | None = None
    over_label_pct: float | None = None


class NutritionEstimate(BaseModel):
    calories: float | None = None
    sugar_g: float | None = None
    caffeine_mg: float | None = None
    sodium_mg: float | None = None


class FormulaVariant(BaseModel):
    formula_id: str
    variant_name: str
    target_use: str | None = None
    ingredients: list[FormulaIngredient]
    excipients: list[dict] = Field(default_factory=list)
    total_serve_weight_g: float | None = None
    nutrition_estimate: NutritionEstimate | None = None
    suggested_claims: list[str] = Field(default_factory=list)
    mixing_instructions: str | None = None
    pilot_testing_priorities: list[str] = Field(default_factory=list)
    rationale: str | None = None


class FormulaBuilderOutput(BaseModel):
    run_id: str
    formulas: list[FormulaVariant]
    confidence_score: float = Field(ge=0, le=1)
    citations: list[CitationSchema] = Field(default_factory=list)
    errors: list[AgentErrorSchema] = Field(default_factory=list)
