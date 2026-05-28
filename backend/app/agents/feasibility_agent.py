from app.agents.base import BaseAgent
from app.agents.constants import AGENT_FEASIBILITY
from app.agents.context import RunContext
from app.agents.helpers import feasibility_status_for_ingredient
from app.agents.citations import mock_citation
from app.schemas.agents.feasibility import FeasibilityOutput

DEFAULT_SERVE_G = 8.0
MAX_SERVE_G = 12.0


class FormulationFeasibilityAgent(BaseAgent):
    name = AGENT_FEASIBILITY
    output_model = FeasibilityOutput

    def execute(self, context: RunContext) -> dict:
        profiles = []
        total_weight = 0.0

        for c in context.candidates():
            iid = c["ingredient_id"]
            status = feasibility_status_for_ingredient(iid)
            dose_mg = 250.0 if "sodium" in iid else 80.0
            total_weight += dose_mg / 1000.0

            taste = "significant_negative" if "vinegar" in iid else "minor"
            if iid in ("monk_fruit", "stevia", "citric_acid"):
                taste = "neutral"

            profiles.append(
                {
                    "ingredient_id": iid,
                    "feasibility_status": status,
                    "solubility_notes": "[MOCK] Assumed soluble at mock dose in 300–500 ml water.",
                    "stability_notes": "[MOCK] Stability not lab-tested in Phase 2.",
                    "taste_impact": taste,
                    "processing_notes": None,
                    "estimated_cost_contribution_aud": None,
                }
            )

        within_limit = total_weight <= MAX_SERVE_G
        overall = "go" if within_limit and total_weight <= DEFAULT_SERVE_G else "go_with_reformulation"
        if total_weight > MAX_SERVE_G:
            overall = "no_go"

        return {
            "run_id": context.run_id,
            "feasibility_profiles": profiles,
            "aggregate_assessment": {
                "total_serve_weight_g": round(total_weight, 2),
                "within_serve_size_limit": within_limit,
                "estimated_calories_per_serve": 12.0,
                "incompatibilities": [],
                "recommended_excipients": ["[MOCK] citric acid", "[MOCK] natural flavour"],
                "overall_feasibility": overall,
            },
            "confidence_score": 0.67,
            "citations": [
                mock_citation(
                    "mock:ff:001",
                    "Mock formulation feasibility assumptions",
                    self.name,
                )
            ],
            "errors": [],
        }
