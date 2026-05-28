from app.agents.base import BaseAgent
from app.agents.citations import mock_citation
from app.agents.constants import AGENT_REPORT
from app.agents.context import RunContext
from app.exports.dossier import build_top_dossiers
from app.exports.report import build_research_report_markdown
from app.schemas.agents.report import ResearchReportOutput


class ResearchReportGeneratorAgent(BaseAgent):
    name = AGENT_REPORT
    output_model = ResearchReportOutput

    def execute(self, context: RunContext) -> dict:
        if not context.ranking:
            return {
                "run_id": context.run_id,
                "report": {
                    "title": "[MOCK/DEMO] Fasting Drink Research Report (incomplete)",
                    "executive_summary": "Ranking output missing; report not generated.",
                    "markdown": "",
                    "sections": [],
                    "disclaimers": ["Not legal or medical advice."],
                    "is_mock": True,
                },
                "dossiers": [],
                "bibliography": [],
                "confidence_score": 0.0,
                "citations": [],
                "errors": [
                    {
                        "code": "UPSTREAM_MISSING",
                        "message": "Ranking required before report generation.",
                        "recoverable": True,
                    }
                ],
            }

        markdown = build_research_report_markdown(context)
        dossiers = build_top_dossiers(context)
        ranked = context.ranking.get("ranked_ingredients", [])
        excluded = context.ranking.get("excluded_ingredients", [])
        formulas = (context.formula or {}).get("formulas", [])

        executive = (
            f"[MOCK/DEMO] Internal report for run {context.run_id}: "
            f"{len(ranked)} ranked ingredients, {len(excluded)} excluded, "
            f"{len(formulas)} formula concept(s). For R&D use only."
        )

        sections = [
            {
                "id": "ranked",
                "heading": "Top Ranked Ingredients",
                "body_markdown": "\n".join(
                    f"- #{r.get('rank')} {r.get('name')} ({r.get('composite_score')}/100)"
                    for r in ranked[:8]
                ),
            },
            {
                "id": "formula",
                "heading": "Formula Concept",
                "body_markdown": formulas[0].get("rationale", "—") if formulas else "No formula built.",
            },
        ]

        return {
            "run_id": context.run_id,
            "report": {
                "title": "[MOCK/DEMO] Fasting Drink Research Report",
                "executive_summary": executive,
                "markdown": markdown,
                "sections": sections,
                "disclaimers": [
                    "Not medical, legal, or regulatory advice.",
                    "Professional FSANZ/TGA/legal review required before launch.",
                    "Mock/demo output only — no live retrieval.",
                ],
                "is_mock": True,
            },
            "dossiers": dossiers,
            "bibliography": [
                {
                    "id": "mock:rr:001",
                    "formatted_citation": "[MOCK/DEMO] Internal mock research bibliography",
                    "source_agent": self.name,
                }
            ],
            "confidence_score": 0.72,
            "citations": [
                mock_citation(
                    "mock:rr:001",
                    "[MOCK/DEMO] Research report generator output",
                    self.name,
                )
            ],
            "errors": [],
        }
