from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import AgentErrorSchema, CitationSchema

PilotDecision = Literal["proceed_to_next_pilot", "iterate_formula", "halt"]


class PilotAnalysisOutput(BaseModel):
    run_id: str
    analysis: dict = Field(default_factory=dict)
    decision: PilotDecision = "halt"
    statistical_notes: str | None = None
    confidence_score: float = Field(ge=0, le=1)
    citations: list[CitationSchema] = Field(default_factory=list)
    errors: list[AgentErrorSchema] = Field(default_factory=list)
