from app.agents.base import BaseAgent
from app.agents.constants import AGENT_RANKING
from app.agents.context import RunContext
from app.agents.helpers import fasting_fit_score, fasting_relevance_score
from app.scoring.engine import build_dimension_scores, score_ingredient
from app.scoring.weights import CANONICAL_WEIGHTS
from app.schemas.agents.ranking import RankingOutput

SHORTLIST_SIZE = 12


class RankingJudgeAgent(BaseAgent):
    name = AGENT_RANKING
    output_model = RankingOutput

    def execute(self, context: RunContext) -> dict:
        if not context.discovery or not context.evidence or not context.safety:
            return {
                "run_id": context.run_id,
                "ranked_ingredients": [],
                "excluded_ingredients": [],
                "benefit_coverage_matrix": {},
                "confidence_score": 0.0,
                "errors": [
                    {
                        "code": "UPSTREAM_MISSING",
                        "message": "Discovery, evidence, or safety output missing.",
                        "recoverable": False,
                    }
                ],
                "weights_used": dict(CANONICAL_WEIGHTS),
            }

        ev_map = {p["ingredient_id"]: p for p in context.evidence.get("evidence_profiles", [])}
        sa_map = {p["ingredient_id"]: p for p in context.safety.get("safety_profiles", [])}
        co_map = {}
        if context.compliance:
            co_map = {
                p["ingredient_id"]: p
                for p in context.compliance.get("compliance_assessment", {}).get(
                    "ingredient_compliance", []
                )
            }
        fe_map = {}
        if context.feasibility:
            fe_map = {p["ingredient_id"]: p for p in context.feasibility.get("feasibility_profiles", [])}

        scored: list[dict] = []
        excluded: list[dict] = []
        benefit_matrix: dict[str, list[str]] = {}

        for c in context.candidates():
            iid = c["ingredient_id"]
            ev = ev_map.get(iid, {})
            sa = sa_map.get(iid, {})
            co = co_map.get(iid, {})
            fe = fe_map.get(iid, {})

            if sa.get("safety_status") == "reject":
                excluded.append(
                    {
                        "ingredient_id": iid,
                        "primary_exclusion_reason": "safety",
                        "notes": "Safety agent reject.",
                    }
                )
                continue
            if co.get("permitted_in_food") is False:
                excluded.append(
                    {
                        "ingredient_id": iid,
                        "primary_exclusion_reason": "compliance",
                        "notes": "Not permitted in food at proposed positioning.",
                    }
                )
                continue
            if fe.get("feasibility_status") == "infeasible":
                excluded.append(
                    {
                        "ingredient_id": iid,
                        "primary_exclusion_reason": "feasibility",
                        "notes": "Infeasible in powder drink format.",
                    }
                )
                continue

            dims = build_dimension_scores(
                evidence_grade=ev.get("overall_grade", "C"),
                fasting_relevance=fasting_relevance_score(c),
                fasting_fit=fasting_fit_score(c),
                safety_status=sa.get("safety_status", "acceptable"),
                compliance_permitted=co.get("permitted_in_food", True),
                tga_risk="low",
                feasibility_status=fe.get("feasibility_status", "feasible"),
                consumer_demand=62.0,
            )
            result = score_ingredient(dims, confidence=0.72)
            rec = "include"
            if result["total_score"] < 65:
                rec = "hold"
            if result["total_score"] < 50:
                rec = "exclude"
            if sa.get("safety_status") == "caution" and result["total_score"] < 78:
                rec = "include_conditional"

            for b in c.get("mapped_benefits", []):
                benefit_matrix.setdefault(b, []).append(iid)

            scored.append(
                {
                    "ingredient_id": iid,
                    "name": c.get("name", iid),
                    "composite_score": result["total_score"],
                    "dimension_scores": result["dimension_scores"],
                    "recommendation": rec,
                    "rationale": (
                        f"[MOCK] Canonical rubric score {result['total_score']}/100 "
                        f"(evidence {dims['evidence']:.0f}, fasting_fit {dims['fasting_fit']:.0f})."
                    ),
                    "conditions": ["Dose cap and label review"] if rec == "include_conditional" else [],
                    "supporting_citation_ids": ["mock:rank:001"],
                }
            )

        scored.sort(key=lambda x: x["composite_score"], reverse=True)
        ranked = [
            s
            for s in scored
            if s["recommendation"] in ("include", "include_conditional")
        ][:SHORTLIST_SIZE]
        for rank, item in enumerate(ranked, start=1):
            item["rank"] = rank

        return {
            "run_id": context.run_id,
            "ranked_ingredients": ranked,
            "excluded_ingredients": excluded,
            "benefit_coverage_matrix": benefit_matrix,
            "confidence_score": 0.73,
            "errors": [],
            "weights_used": dict(CANONICAL_WEIGHTS),
        }
