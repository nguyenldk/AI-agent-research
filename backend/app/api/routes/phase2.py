"""Phase 2 research run endpoints and artifact retrieval."""

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.dependencies import require_read_access, require_run_create
from app.agents.constants import AGENT_RANKING, AGENT_REPORT
from app.agents.registry import PHASE2_PIPELINE, get_pipeline_for_version
from app.core.config import Settings, get_settings
from app.db.models import FormulaVersion, IngredientDossier, IngredientScore, ResearchReport
from app.db.session import get_db
from app.orchestrator.runner import Orchestrator
from app.scoring.weights import CANONICAL_WEIGHTS, SCORING_RUBRIC_VERSION
from app.services.export_guard_enforcement import (
    enforce_formula_export,
    enforce_markdown_export,
)

router = APIRouter(prefix="/runs", tags=["phase2"])


class Phase2RunResponse(BaseModel):
    run_id: str
    status: str
    message: str
    agent_mode: str
    pipeline_version: str
    agents_executed: list[str]


def _phase2_settings() -> Settings:
    base = get_settings()
    return Settings(
        database_url=base.database_url,
        project_root=base.project_root,
        agent_mode=base.agent_mode,
        pipeline_version="phase2",
        enable_pilot_upload=base.enable_pilot_upload,
    )


def _ranking_traceability(db: Session, run_id: str) -> tuple[dict, str]:
    """Weights and rubric version from ranking agent output (canonical fallback)."""
    orch = Orchestrator(db)
    out = orch.get_agent_output(run_id, AGENT_RANKING) or {}
    weights = out.get("weights_used") or dict(CANONICAL_WEIGHTS)
    return weights, SCORING_RUBRIC_VERSION


def _require_phase2_run(run, run_id: str):  # noqa: ANN001
    if (run.pipeline_version or "phase1") != "phase2":
        raise HTTPException(
            status_code=400,
            detail=f"Run {run_id} is not a Phase 2 run (pipeline_version={run.pipeline_version}).",
        )


@router.post("/phase2", response_model=Phase2RunResponse, dependencies=[Depends(require_run_create)])
def start_phase2_run(db: Session = Depends(get_db)):
    """Start a Phase 2 mock pipeline (formula + report + dossiers)."""
    settings = _phase2_settings()
    try:
        settings.validate_runtime()
    except NotImplementedError as e:
        raise HTTPException(status_code=501, detail=str(e)) from e

    pipeline = get_pipeline_for_version("phase2")
    orch = Orchestrator(db, settings)
    run = orch.create_run()
    run = orch.execute_pipeline(run.id, pipeline_version="phase2")

    return Phase2RunResponse(
        run_id=run.id,
        status=run.status,
        message=(
            "Phase 2 mock pipeline completed."
            if run.status == "completed"
            else (run.error_message or "Run failed")
        ),
        agent_mode=settings.agent_mode,
        pipeline_version="phase2",
        agents_executed=pipeline,
    )


@router.get("/{run_id}/ranked", dependencies=[Depends(require_read_access)])
def get_ranked_ingredients(run_id: str, db: Session = Depends(get_db)):
    from app.db.models import ResearchRun

    run = db.get(ResearchRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")
    _require_phase2_run(run, run_id)

    rows = (
        db.query(IngredientScore)
        .filter(IngredientScore.run_id == run_id, IngredientScore.rank.isnot(None))
        .order_by(IngredientScore.rank)
        .all()
    )
    weights_used, scoring_rubric_version = _ranking_traceability(db, run_id)

    if not rows:
        out = Orchestrator(db).get_agent_output(run_id, AGENT_RANKING)
        if not out:
            raise HTTPException(status_code=404, detail="No ranking data for run")
        return {
            "run_id": run_id,
            "is_mock": True,
            "scoring_rubric_version": scoring_rubric_version,
            "weights_used": weights_used,
            "ranked_ingredients": out.get("ranked_ingredients", []),
        }

    return {
        "run_id": run_id,
        "is_mock": True,
        "scoring_rubric_version": scoring_rubric_version,
        "weights_used": weights_used,
        "ranked_ingredients": [
            {
                "ingredient_id": r.ingredient_id,
                "rank": r.rank,
                "total_score": r.total_score,
                "composite_score": r.total_score,
                "recommendation": r.recommendation,
                "dimension_scores": r.dimension_scores,
            }
            for r in rows
        ],
    }


@router.get("/{run_id}/formulas", dependencies=[Depends(require_read_access)])
def get_formula_concepts(run_id: str, db: Session = Depends(get_db)):
    from app.db.models import ResearchRun

    run = db.get(ResearchRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")
    _require_phase2_run(run, run_id)

    rows = db.query(FormulaVersion).filter(FormulaVersion.run_id == run_id).all()
    if not rows:
        orch = Orchestrator(db)
        out = orch.get_agent_output(run_id, "formula_builder")
        if not out:
            raise HTTPException(status_code=404, detail="No formula data for run")
        formulas = out.get("formulas", [])
    else:
        formulas = [r.formula_json for r in rows]

    enforce_formula_export(formulas)
    return {"run_id": run_id, "is_mock": True, "formulas": formulas}


@router.get("/{run_id}/dossiers", dependencies=[Depends(require_read_access)])
def list_dossiers(run_id: str, db: Session = Depends(get_db)):
    from app.db.models import ResearchRun

    run = db.get(ResearchRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")
    _require_phase2_run(run, run_id)

    rows = db.query(IngredientDossier).filter(IngredientDossier.run_id == run_id).all()
    return {
        "run_id": run_id,
        "is_mock": True,
        "dossiers": [
            {"ingredient_id": d.ingredient_id, "markdown_preview": d.markdown[:200]}
            for d in rows
        ],
    }


@router.get("/{run_id}/dossiers/{ingredient_id}", dependencies=[Depends(require_read_access)])
def get_dossier_markdown(run_id: str, ingredient_id: str, db: Session = Depends(get_db)):
    from app.db.models import ResearchRun

    run = db.get(ResearchRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")
    _require_phase2_run(run, run_id)

    row = (
        db.query(IngredientDossier)
        .filter(
            IngredientDossier.run_id == run_id,
            IngredientDossier.ingredient_id == ingredient_id,
        )
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail=f"No dossier for {ingredient_id}")
    headers = {"X-Mock-Demo": "true"}
    guard_headers = enforce_markdown_export(row.markdown)
    if guard_headers:
        headers.update(guard_headers)
    return Response(
        content=row.markdown,
        media_type="text/markdown; charset=utf-8",
        headers=headers,
    )


@router.get("/{run_id}/report", dependencies=[Depends(require_read_access)])
def get_research_report_markdown(run_id: str, db: Session = Depends(get_db)):
    from app.db.models import ResearchRun

    run = db.get(ResearchRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")
    _require_phase2_run(run, run_id)

    row = db.query(ResearchReport).filter(ResearchReport.run_id == run_id).first()
    if not row:
        orch = Orchestrator(db)
        out = orch.get_agent_output(run_id, AGENT_REPORT)
        if not out:
            raise HTTPException(status_code=404, detail="No research report for run")
        markdown = out.get("report", {}).get("markdown", "")
    else:
        markdown = row.markdown

    if not markdown:
        raise HTTPException(status_code=404, detail="Report markdown empty")
    headers = {"X-Mock-Demo": "true"}
    guard_headers = enforce_markdown_export(markdown)
    if guard_headers:
        headers.update(guard_headers)
    return Response(
        content=markdown,
        media_type="text/markdown; charset=utf-8",
        headers=headers,
    )
