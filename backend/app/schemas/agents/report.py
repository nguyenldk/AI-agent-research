from pydantic import BaseModel, Field

from app.schemas.common import AgentErrorSchema, CitationSchema


class ReportSection(BaseModel):
    id: str
    heading: str
    body_markdown: str = ""


class ReportBody(BaseModel):
    title: str
    executive_summary: str = ""
    markdown: str = ""
    sections: list[ReportSection] = Field(default_factory=list)
    disclaimers: list[str] = Field(default_factory=list)
    is_mock: bool = True


class BibliographyEntry(BaseModel):
    id: str
    formatted_citation: str
    source_agent: str | None = None


class DossierPreview(BaseModel):
    ingredient_id: str
    name: str | None = None
    rank: int | None = None
    markdown: str = ""


class ResearchReportOutput(BaseModel):
    run_id: str
    report: ReportBody
    dossiers: list[DossierPreview] = Field(default_factory=list)
    bibliography: list[BibliographyEntry] = Field(default_factory=list)
    confidence_score: float = Field(ge=0, le=1)
    citations: list[CitationSchema] = Field(default_factory=list)
    errors: list[AgentErrorSchema] = Field(default_factory=list)
