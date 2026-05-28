from pydantic import BaseModel, Field

from app.schemas.common import AgentErrorSchema, CitationSchema


class TypicalUseLevel(BaseModel):
    min: float | None = None
    max: float | None = None
    source_note: str | None = None


class DiscoveryCandidate(BaseModel):
    ingredient_id: str
    name: str
    category: str
    mapped_benefits: list[str]
    rationale: str
    synonyms: list[str] = Field(default_factory=list)
    typical_use_level_mg_per_serve: TypicalUseLevel | None = None
    discovery_source_types: list[str] = Field(default_factory=list)
    citation_ids: list[str] = Field(default_factory=list)


class DiscoveryOutput(BaseModel):
    run_id: str
    candidates: list[DiscoveryCandidate]
    search_queries_used: list[str] = Field(default_factory=list)
    confidence_score: float = Field(ge=0, le=1)
    citations: list[CitationSchema] = Field(default_factory=list)
    errors: list[AgentErrorSchema] = Field(default_factory=list)
