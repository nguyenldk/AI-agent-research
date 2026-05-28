from pydantic import BaseModel, Field

from app.schemas.common import AgentErrorSchema, CitationSchema


class SegmentProfile(BaseModel):
    segment: str
    jobs_to_be_done: list[str] = Field(default_factory=list)
    pain_points: list[str] = Field(default_factory=list)
    preferred_claims_language: list[str] = Field(default_factory=list)
    price_sensitivity: str = "medium"


class MessagingGuidance(BaseModel):
    do: list[str] = Field(default_factory=list)
    dont: list[str] = Field(default_factory=list)


class ConsumerInsights(BaseModel):
    segment_profiles: list[SegmentProfile] = Field(default_factory=list)
    competitive_landscape: list[dict] = Field(default_factory=list)
    messaging_do_and_dont: MessagingGuidance = Field(default_factory=MessagingGuidance)


class ConsumerInsightOutput(BaseModel):
    run_id: str
    insights: ConsumerInsights
    confidence_score: float = Field(ge=0, le=1)
    citations: list[CitationSchema] = Field(default_factory=list)
    errors: list[AgentErrorSchema] = Field(default_factory=list)
