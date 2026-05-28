from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.dependencies import require_read_access, require_run_create
from app.agents.constants import AGENT_FORMULA, AGENT_REPORT
from app.agents.registry import PHASE1_PIPELINE, get_pipeline_for_version
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.orchestrator.runner import Orchestrator

router = APIRouter(prefix="/runs", tags=["runs"])

PHASE1_PIPELINE_VERSION = "phase1"


def _phase1_settings() -> Settings:
    """Phase 1 run settings — ignores PIPELINE_VERSION env (POST /api/runs is always phase1)."""
    base = get_settings()
    return Settings(
        database_url=base.database_url,
        project_root=base.project_root,
        agent_mode=base.agent_mode,
        pipeline_version=PHASE1_PIPELINE_VERSION,
        enable_pilot_upload=base.enable_pilot_upload,
    )


class RunCreateResponse(BaseModel):
    run_id: str
    status: str
    message: str
    agent_mode: str
    pipeline_version: str
    agents_executed: list[str]


class RunDetailResponse(BaseModel):
    run_id: str
    status: str
    agent_mode: str
    pipeline_version: str
    started_at: str | None
    completed_at: str | None
    executions: list
    top_ranked: list
    formulas: list
    config: dict


@router.post("", response_model=RunCreateResponse, dependencies=[Depends(require_run_create)])
def start_research_run(db: Session = Depends(get_db)):
    """Phase 1 only (six agents). Use POST /api/runs/phase2 for Phase 2. Requires alembic upgrade head."""
    settings = _phase1_settings()
    try:
        settings.validate_runtime()
    except NotImplementedError as e:
        raise HTTPException(status_code=501, detail=str(e)) from e

    pipeline = PHASE1_PIPELINE
    orch = Orchestrator(db, settings)
    run = orch.create_run()
    run = orch.execute_pipeline(run.id, pipeline_version=PHASE1_PIPELINE_VERSION)

    return RunCreateResponse(
        run_id=run.id,
        status=run.status,
        message=(
            "Phase 1 mock pipeline completed."
            if run.status == "completed"
            else (run.error_message or "Run failed")
        ),
        agent_mode=settings.agent_mode,
        pipeline_version=PHASE1_PIPELINE_VERSION,
        agents_executed=pipeline,
    )


@router.get("/{run_id}", response_model=RunDetailResponse, dependencies=[Depends(require_read_access)])
def get_run(run_id: str, db: Session = Depends(get_db)):
    orch = Orchestrator(db)
    try:
        summary = orch.get_run_summary(run_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    return RunDetailResponse(**summary)


@router.get("/{run_id}/agents/{agent_name}", dependencies=[Depends(require_read_access)])
def get_agent_output(run_id: str, agent_name: str, db: Session = Depends(get_db)):
    settings = get_settings()
    allowed = set(get_pipeline_for_version("phase1"))
    allowed.update(
        {
            "consumer_insight",
            "pilot_data_analysis",
            AGENT_REPORT,
            AGENT_FORMULA,
        }
    )
    if agent_name not in allowed:
        raise HTTPException(status_code=400, detail=f"Unknown agent: {agent_name}")
    orch = Orchestrator(db)
    try:
        output = orch.get_agent_output(run_id, agent_name)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    if output is None:
        raise HTTPException(status_code=404, detail=f"No output for agent {agent_name}")
    return {"run_id": run_id, "agent_name": agent_name, "output": output}
