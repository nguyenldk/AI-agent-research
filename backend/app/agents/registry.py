from app.agents.base import BaseAgent
from app.agents.compliance_agent import ComplianceAgent
from app.agents.constants import (
    AGENT_COMPLIANCE,
    AGENT_CONSUMER,
    AGENT_DISCOVERY,
    AGENT_EVIDENCE,
    AGENT_FEASIBILITY,
    AGENT_FORMULA,
    AGENT_PILOT,
    AGENT_RANKING,
    AGENT_REPORT,
    AGENT_SAFETY,
)
from app.agents.consumer_insight_agent import ConsumerInsightAgent
from app.agents.discovery_agent import IngredientDiscoveryAgent
from app.agents.evidence_agent import ScientificEvidenceAgent
from app.agents.feasibility_agent import FormulationFeasibilityAgent
from app.agents.formula_agent import FormulaBuilderAgent
from app.agents.pilot_analysis_agent import PilotDataAnalysisAgent
from app.agents.ranking_agent import RankingJudgeAgent
from app.agents.report_generator_agent import ResearchReportGeneratorAgent
from app.agents.safety_agent import SafetyAgent

PHASE1_PIPELINE = [
    AGENT_DISCOVERY,
    AGENT_EVIDENCE,
    AGENT_SAFETY,
    AGENT_COMPLIANCE,
    AGENT_FEASIBILITY,
    AGENT_RANKING,
]

PHASE2_PIPELINE = PHASE1_PIPELINE + [AGENT_FORMULA, AGENT_REPORT]

_AGENT_CLASSES: dict[str, type[BaseAgent]] = {
    AGENT_DISCOVERY: IngredientDiscoveryAgent,
    AGENT_EVIDENCE: ScientificEvidenceAgent,
    AGENT_CONSUMER: ConsumerInsightAgent,
    AGENT_SAFETY: SafetyAgent,
    AGENT_COMPLIANCE: ComplianceAgent,
    AGENT_FEASIBILITY: FormulationFeasibilityAgent,
    AGENT_RANKING: RankingJudgeAgent,
    AGENT_FORMULA: FormulaBuilderAgent,
    AGENT_PILOT: PilotDataAnalysisAgent,
    AGENT_REPORT: ResearchReportGeneratorAgent,
}

CONTEXT_KEYS: dict[str, str] = {
    AGENT_DISCOVERY: "discovery",
    AGENT_EVIDENCE: "evidence",
    AGENT_CONSUMER: "consumer",
    AGENT_SAFETY: "safety",
    AGENT_COMPLIANCE: "compliance",
    AGENT_FEASIBILITY: "feasibility",
    AGENT_RANKING: "ranking",
    AGENT_FORMULA: "formula",
    AGENT_PILOT: "pilot",
    AGENT_REPORT: "report",
}


def get_pipeline_for_version(version: str) -> list[str]:
    v = (version or "phase1").strip().lower()
    if v == "phase1":
        return list(PHASE1_PIPELINE)
    if v == "phase2":
        return list(PHASE2_PIPELINE)
    raise ValueError(f"Unknown pipeline version: {version!r}")


def get_agent(agent_name: str) -> BaseAgent:
    cls = _AGENT_CLASSES.get(agent_name)
    if not cls:
        raise KeyError(f"Unknown agent: {agent_name}")
    return cls()
