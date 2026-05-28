from app.agents.base import BaseAgent
from app.agents.constants import AGENT_COMPLIANCE
from app.agents.context import RunContext
from app.agents.helpers import compliance_permitted
from app.agents.citations import mock_citation
from app.schemas.agents.compliance import ComplianceOutput


class ComplianceAgent(BaseAgent):
    name = AGENT_COMPLIANCE
    output_model = ComplianceOutput

    def execute(self, context: RunContext) -> dict:
        rules = context.config.get("compliance", {})
        safer = rules.get("safer_language", [])
        avoid = context.brief.get("claims_to_avoid", [])

        ingredient_compliance = []
        for c in context.candidates():
            iid = c["ingredient_id"]
            permitted = compliance_permitted(iid)
            ingredient_compliance.append(
                {
                    "ingredient_id": iid,
                    "permitted_in_food": permitted,
                    "max_level_notes": None if permitted else "[MOCK] Elevated claim/dose risk — review required.",
                    "novel_food_status": "possibly_novel" if iid == "bhb_ketones" else "not_novel",
                    "labeling_requirements": [],
                }
            )

        default_claim = safer[0] if safer else "Supports hydration during fasting"
        claim_reviews = [
            {
                "original_claim": default_claim,
                "status": "permitted",
                "recommended_wording": default_claim,
                "regulatory_basis": "[MOCK] General food-style claim — FSANZ review still required.",
                "citation_ids": ["mock:ac:001"],
            }
        ]
        for prohibited in avoid[:3]:
            claim_reviews.append(
                {
                    "original_claim": prohibited,
                    "status": "not_permitted",
                    "recommended_wording": "Remove or rephrase per australia_claim_guardrails.md",
                    "regulatory_basis": "[MOCK] Disease or high-risk claim from product brief.",
                    "citation_ids": ["mock:ac:002"],
                }
            )

        return {
            "run_id": context.run_id,
            "compliance_assessment": {
                "product_classification": {
                    "recommended_category": "general_food_beverage",
                    "tga_risk": "low",
                    "rationale": "[MOCK] Powder drink for healthy adults; not positioned as a therapeutic good.",
                },
                "ingredient_compliance": ingredient_compliance,
                "claim_reviews": claim_reviews,
                "mandatory_statements": [
                    rules.get("disclaimer", "Compliance output is risk screening only, not legal advice."),
                    "Professional FSANZ/TGA/legal review required before launch.",
                ],
                "prohibited_claims_detected": [],
            },
            "confidence_score": 0.69,
            "citations": [
                mock_citation(
                    "mock:ac:001",
                    "Mock compliance rules loader",
                    self.name,
                    excerpt="docs/compliance/australia_claim_guardrails.md",
                ),
                mock_citation(
                    "mock:ac:002",
                    "Product brief claims_to_avoid",
                    self.name,
                ),
            ],
            "errors": [],
        }
