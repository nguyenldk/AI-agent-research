from app.agents.base import BaseAgent
from app.agents.constants import AGENT_FORMULA
from app.agents.context import RunContext
from app.agents.citations import mock_citation
from app.schemas.agents.formula import FormulaBuilderOutput

# Mock doses (mg per serve) by ingredient slug
DOSE_MG: dict[str, float] = {
    "sodium_chloride": 180.0,
    "potassium_citrate": 150.0,
    "magnesium_glycinate": 100.0,
    "magnesium_citrate": 100.0,
    "l_theanine": 100.0,
    "caffeine": 75.0,
    "citric_acid": 400.0,
    "monk_fruit": 30.0,
}


class FormulaBuilderAgent(BaseAgent):
    name = AGENT_FORMULA
    output_model = FormulaBuilderOutput

    def execute(self, context: RunContext) -> dict:
        if not context.ranking:
            return {
                "run_id": context.run_id,
                "formulas": [],
                "confidence_score": 0.0,
                "citations": [],
                "errors": [
                    {
                        "code": "UPSTREAM_MISSING",
                        "message": "Ranking output required before formula build.",
                        "recoverable": True,
                    }
                ],
            }

        ranked = context.ranking.get("ranked_ingredients", [])
        hydration = [r for r in ranked if "sodium" in r["ingredient_id"] or "potassium" in r["ingredient_id"] or "magnesium" in r["ingredient_id"]][:4]
        focus = [r for r in ranked if r["ingredient_id"] in ("l_theanine", "caffeine", "green_tea_extract", "matcha")][:3]

        formulas = []
        formulas.append(self._build_variant(context, "V1_hydration_focus", "Clean fasting hydration", hydration or ranked[:5]))
        if focus:
            formulas.append(
                self._build_variant(context, "V2_calm_energy", "Calm energy fasting", (hydration[:2] + focus)[:6])
            )

        return {
            "run_id": context.run_id,
            "formulas": formulas,
            "confidence_score": 0.68,
            "citations": [
                mock_citation("mock:fb:001", "Mock formula builder output", self.name),
            ],
            "errors": [],
        }

    def _build_variant(
        self,
        context: RunContext,
        formula_id: str,
        variant_name: str,
        selected: list[dict],
    ) -> dict:
        ingredients = []
        total_mg = 0.0
        caffeine_mg = 0.0
        sodium_mg = 0.0

        for item in selected:
            iid = item["ingredient_id"]
            dose = DOSE_MG.get(iid, 50.0)
            total_mg += dose
            if iid == "caffeine" or "tea" in iid or iid == "matcha":
                caffeine_mg += dose if iid == "caffeine" else 40.0
            if "sodium" in iid:
                sodium_mg += dose * 0.4

            ingredients.append(
                {
                    "ingredient_id": iid,
                    "name": item.get("name", iid),
                    "mg_per_serve": dose,
                    "function": self._function_label(iid),
                }
            )

        safer_claims = context.config.get("compliance", {}).get("safer_language", [])
        suggested = [
            c for c in safer_claims[:3]
            if c
        ] or ["Supports hydration during fasting", "Low sugar"]

        return {
            "formula_id": formula_id,
            "variant_name": variant_name,
            "target_use": "Intermittent fasting hydration and focus support",
            "ingredients": ingredients,
            "excipients": [{"name": "citric acid", "mg_per_serve": 200.0, "function": "acidity"}],
            "total_serve_weight_g": round(total_mg / 1000.0, 2),
            "nutrition_estimate": {
                "calories": 10.0,
                "sugar_g": 0.2,
                "caffeine_mg": round(caffeine_mg, 1),
                "sodium_mg": round(sodium_mg, 1),
            },
            "suggested_claims": suggested,
            "mixing_instructions": "Add one sachet to 350–500 ml cold water; stir until dissolved.",
            "pilot_testing_priorities": ["taste", "solubility", "GI tolerance", "hunger scores"],
            "rationale": "[MOCK] Built from top-ranked include/include_conditional ingredients.",
        }

    @staticmethod
    def _function_label(ingredient_id: str) -> str:
        if "sodium" in ingredient_id or "potassium" in ingredient_id or "magnesium" in ingredient_id:
            return "electrolyte"
        if ingredient_id in ("caffeine", "matcha", "green_tea_extract"):
            return "stimulant"
        if ingredient_id == "l_theanine":
            return "calm_focus"
        return "supporting"
