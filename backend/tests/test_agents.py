import pytest

from app.agents.compliance_agent import ComplianceAgent
from app.agents.consumer_insight_agent import ConsumerInsightAgent
from app.agents.discovery_agent import IngredientDiscoveryAgent
from app.agents.evidence_agent import ScientificEvidenceAgent
from app.agents.feasibility_agent import FormulationFeasibilityAgent
from app.agents.formula_agent import FormulaBuilderAgent
from app.agents.pilot_analysis_agent import PilotDataAnalysisAgent
from app.agents.ranking_agent import RankingJudgeAgent
from app.agents.registry import get_agent
from app.agents.report_generator_agent import ResearchReportGeneratorAgent
from app.agents.safety_agent import SafetyAgent
from app.schemas.agents import (
    ComplianceOutput,
    ConsumerInsightOutput,
    DiscoveryOutput,
    EvidenceOutput,
    FeasibilityOutput,
    FormulaBuilderOutput,
    PilotAnalysisOutput,
    RankingOutput,
    ResearchReportOutput,
    SafetyOutput,
)

def test_ten_agent_schemas_validate(sample_context):
    ctx = sample_context
    steps = [
        (IngredientDiscoveryAgent, DiscoveryOutput, "discovery"),
        (ScientificEvidenceAgent, EvidenceOutput, "evidence"),
        (ConsumerInsightAgent, ConsumerInsightOutput, "consumer"),
        (SafetyAgent, SafetyOutput, "safety"),
        (ComplianceAgent, ComplianceOutput, "compliance"),
        (FormulationFeasibilityAgent, FeasibilityOutput, "feasibility"),
        (RankingJudgeAgent, RankingOutput, "ranking"),
        (FormulaBuilderAgent, FormulaBuilderOutput, "formula"),
        (PilotDataAnalysisAgent, PilotAnalysisOutput, "pilot"),
        (ResearchReportGeneratorAgent, ResearchReportOutput, "report"),  # needs ranking+formula in ctx
    ]
    for cls, schema, key in steps:
        out = cls().run(ctx)
        schema.model_validate(out)
        setattr(ctx, key, out)


def test_mock_citations_labeled(sample_context):
    out = IngredientDiscoveryAgent().run(sample_context)
    for c in out["citations"]:
        assert c["is_mock"] is True
        assert "[MOCK/DEMO]" in c["title"]


def test_stub_agents_in_registry():
    for name in ("consumer_insight", "pilot_data_analysis", "research_report_generator"):
        assert get_agent(name) is not None
