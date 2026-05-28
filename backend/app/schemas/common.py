"""Shared Pydantic schemas."""

from typing import Any

from pydantic import BaseModel, Field


class CitationSchema(BaseModel):
    id: str
    type: str
    title: str
    url: str | None = None
    accessed_at: str | None = None
    excerpt: str | None = None
    is_mock: bool = False


class AgentErrorSchema(BaseModel):
    code: str
    message: str
    recoverable: bool = True
    context: dict[str, Any] | None = None


class AgentOutputBase(BaseModel):
    run_id: str
    confidence_score: float = Field(ge=0, le=1)
    citations: list[CitationSchema] = Field(default_factory=list)
    errors: list[AgentErrorSchema] = Field(default_factory=list)
