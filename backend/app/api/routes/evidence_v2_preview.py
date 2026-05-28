"""Gated shadow endpoint for evidence_score_v2 preview (Phase 13)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.dependencies import require_preview_access
from app.core.config import get_settings
from app.db.session import get_db
from app.orchestrator.runner import Orchestrator
from app.schemas.evidence_v2_preview_api import EvidenceV2PreviewResponse
from app.services.evidence_v2_preview import (
    build_evidence_v2_preview,
    scientific_evidence_agent_name,
)

router = APIRouter(prefix="/runs", tags=["evidence-v2-preview"])


@router.get(
    "/{run_id}/evidence-v2-preview",
    response_model=EvidenceV2PreviewResponse,
    dependencies=[Depends(require_preview_access)],
)
def get_evidence_v2_preview(run_id: str, db: Session = Depends(get_db)) -> EvidenceV2PreviewResponse:
    """
    Internal read-only evidence v2 preview. Disabled unless ENABLE_EVIDENCE_V2_PREVIEW=true.
    Does not change ranking, total_score, or persisted scores.
    """
    settings = get_settings()
    if not settings.enable_evidence_v2_preview:
        raise HTTPException(
            status_code=404,
            detail="Evidence v2 preview is disabled (ENABLE_EVIDENCE_V2_PREVIEW=false).",
        )

    from app.db.models import ResearchRun

    run = db.get(ResearchRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")

    orch = Orchestrator(db)
    try:
        output = orch.get_agent_output(run_id, scientific_evidence_agent_name())
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e

    return build_evidence_v2_preview(run_id, output)
