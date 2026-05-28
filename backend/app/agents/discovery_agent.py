from app.agents.base import BaseAgent
from app.agents.constants import AGENT_DISCOVERY
from app.agents.context import RunContext
from app.agents.helpers import mapped_benefits
from app.agents.citations import mock_citation
from app.schemas.agents.discovery import DiscoveryOutput


class IngredientDiscoveryAgent(BaseAgent):
    name = AGENT_DISCOVERY
    output_model = DiscoveryOutput

    def execute(self, context: RunContext) -> dict:
        candidates = []
        for i, seed in enumerate(context.seeds):
            category = seed.get("category") or "other"
            candidates.append(
                {
                    "ingredient_id": seed["id"],
                    "name": seed["name"],
                    "category": category,
                    "mapped_benefits": mapped_benefits(category, seed.get("proposed_function", "")),
                    "rationale": seed.get("notes") or "Seed ingredient from docs/data/seed_ingredients.csv.",
                    "discovery_source_types": ["seed_expansion"],
                    "citation_ids": [f"mock:disc:{i:03d}"],
                }
            )

        citations = [
            mock_citation(
                f"mock:disc:{i:03d}",
                f"Seed list entry: {seed['name']}",
                self.name,
                excerpt=seed.get("notes", ""),
            )
            for i, seed in enumerate(context.seeds[:5])
        ]
        citations.append(
            mock_citation(
                "mock:disc:brief",
                "Product brief target benefits",
                self.name,
                excerpt=", ".join(context.brief.get("target_benefits", [])[:5]),
            )
        )

        return {
            "run_id": context.run_id,
            "candidates": candidates,
            "search_queries_used": [
                "[mock] seed_ingredients.csv",
                "[mock] docs/product/fasting_drink_product_brief.md",
            ],
            "confidence_score": 0.74,
            "citations": citations,
            "errors": [],
        }
