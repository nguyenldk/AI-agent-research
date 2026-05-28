from app.agents.base import BaseAgent
from app.agents.constants import AGENT_PILOT
from app.agents.context import RunContext
from app.schemas.agents.pilot import PilotAnalysisOutput


class PilotDataAnalysisAgent(BaseAgent):
    name = AGENT_PILOT
    output_model = PilotAnalysisOutput

    def execute(self, context: RunContext) -> dict:
        return {
            "run_id": context.run_id,
            "analysis": {"note": "[MOCK] Pilot analysis not run — Phase 4 feature."},
            "decision": "halt",
            "statistical_notes": "Pilot loop disabled in Phase 0–1.",
            "confidence_score": 0.0,
            "citations": [],
            "errors": [
                {
                    "code": "PHASE_NOT_ENABLED",
                    "message": "Pilot Data Analysis is stub-only until Phase 4.",
                    "recoverable": True,
                }
            ],
        }
