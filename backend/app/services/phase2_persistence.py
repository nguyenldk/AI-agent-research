"""Persist Phase 2 normalized artifacts after pipeline completion."""

from typing import Any

from sqlalchemy.orm import Session

from app.agents.context import RunContext
from app.db.models import FormulaVersion, IngredientDossier, IngredientScore, ResearchReport


def persist_phase2_artifacts(db: Session, run_id: str, ctx: RunContext) -> None:
    """Store scores, formulas, dossiers, and research report for a completed Phase 2 run."""
    db.query(IngredientScore).filter(IngredientScore.run_id == run_id).delete()
    db.query(FormulaVersion).filter(FormulaVersion.run_id == run_id).delete()
    db.query(IngredientDossier).filter(IngredientDossier.run_id == run_id).delete()
    db.query(ResearchReport).filter(ResearchReport.run_id == run_id).delete()

    if ctx.ranking:
        for item in ctx.ranking.get("ranked_ingredients", []):
            db.add(
                IngredientScore(
                    run_id=run_id,
                    ingredient_id=item["ingredient_id"],
                    rank=item.get("rank"),
                    total_score=float(item.get("composite_score", 0)),
                    recommendation=item.get("recommendation"),
                    dimension_scores=item.get("dimension_scores"),
                    is_mock=True,
                )
            )
        for item in ctx.ranking.get("excluded_ingredients", []):
            db.add(
                IngredientScore(
                    run_id=run_id,
                    ingredient_id=item["ingredient_id"],
                    rank=None,
                    total_score=None,
                    recommendation="exclude",
                    dimension_scores={"primary_exclusion_reason": item.get("primary_exclusion_reason")},
                    is_mock=True,
                )
            )

    if ctx.formula:
        for f in ctx.formula.get("formulas", []):
            db.add(
                FormulaVersion(
                    run_id=run_id,
                    formula_id=f.get("formula_id", ""),
                    variant_name=f.get("variant_name"),
                    formula_json=f,
                    is_mock=True,
                )
            )

    dossiers: list[dict[str, Any]] = []
    if ctx.report:
        dossiers = ctx.report.get("dossiers", [])
    if not dossiers and ctx.ranking:
        from app.exports.dossier import build_top_dossiers

        dossiers = build_top_dossiers(ctx)

    for d in dossiers:
        db.add(
            IngredientDossier(
                run_id=run_id,
                ingredient_id=d["ingredient_id"],
                markdown=d["markdown"],
                is_mock=True,
            )
        )

    if ctx.report:
        body = ctx.report.get("report", {})
        db.add(
            ResearchReport(
                run_id=run_id,
                title=body.get("title", "[MOCK/DEMO] Research Report"),
                markdown=body.get("markdown", ""),
                report_json=ctx.report,
                is_mock=True,
            )
        )

    db.commit()
