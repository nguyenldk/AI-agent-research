from app.agents.base import BaseAgent
from app.agents.citations import mock_citation
from app.agents.constants import AGENT_CONSUMER
from app.agents.context import RunContext
from app.schemas.agents.consumer import ConsumerInsightOutput


class ConsumerInsightAgent(BaseAgent):
    name = AGENT_CONSUMER
    output_model = ConsumerInsightOutput

    def execute(self, context: RunContext) -> dict:
        brief = context.brief
        return {
            "run_id": context.run_id,
            "insights": {
                "segment_profiles": [
                    {
                        "segment": "Intermittent fasting beginners",
                        "jobs_to_be_done": ["Stay hydrated", "Manage hunger during fasting"],
                        "pain_points": ["Afternoon energy dip"],
                        "preferred_claims_language": brief.get("target_benefits", [])[:2],
                        "price_sensitivity": "medium",
                    }
                ],
                "competitive_landscape": [],
                "messaging_do_and_dont": {
                    "do": ["Supports hydration during fasting"],
                    "dont": brief.get("claims_to_avoid", [])[:3],
                },
            },
            "confidence_score": 0.58,
            "citations": [
                mock_citation(
                    "mock:ci:001",
                    "Mock AU consumer signal (not real market research)",
                    self.name,
                )
            ],
            "errors": [
                {
                    "code": "STUB_ONLY",
                    "message": "Consumer Insight is mock-only; not in Phase 1 default pipeline.",
                    "recoverable": True,
                }
            ],
        }
