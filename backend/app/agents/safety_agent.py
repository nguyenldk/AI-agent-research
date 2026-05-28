from app.agents.base import BaseAgent
from app.agents.constants import AGENT_SAFETY
from app.agents.context import RunContext
from app.agents.helpers import safety_status_for_ingredient
from app.agents.citations import mock_citation
from app.schemas.agents.safety import SafetyOutput


class SafetyAgent(BaseAgent):
    name = AGENT_SAFETY
    output_model = SafetyOutput

    def execute(self, context: RunContext) -> dict:
        profiles = []
        caffeine_ids: list[str] = []

        for c in context.candidates():
            iid = c["ingredient_id"]
            status = safety_status_for_ingredient(iid)
            if iid in ("caffeine", "green_tea_extract", "matcha"):
                caffeine_ids.append(iid)

            allergen_flags: list[str] = []
            if "whey" in iid:
                allergen_flags.append("dairy")

            profiles.append(
                {
                    "ingredient_id": iid,
                    "safety_status": status,
                    "proposed_dose_assessment": "[MOCK] Typical single-serve beverage dose assumed.",
                    "ul_or_adi_reference": None,
                    "contraindications": [],
                    "drug_interactions": [],
                    "adverse_effects_common": ["GI discomfort"] if status == "caution" else [],
                    "allergen_flags": allergen_flags,
                    "pregnancy_lactation": "consult_hp",
                    "rationale": f"[MOCK] Safety screen: {status}.",
                    "citation_ids": ["mock:sa:001"],
                }
            )

        combination_flags = []
        if len(caffeine_ids) > 1:
            combination_flags.append(
                {
                    "ingredient_ids": caffeine_ids,
                    "severity": "warning",
                    "description": "[MOCK] Multiple caffeine sources — monitor total caffeine per serve.",
                }
            )

        return {
            "run_id": context.run_id,
            "safety_profiles": profiles,
            "combination_flags": combination_flags,
            "confidence_score": 0.71,
            "citations": [
                mock_citation("mock:sa:001", "Mock safety reference (not a real monograph)", self.name)
            ],
            "errors": [],
        }
