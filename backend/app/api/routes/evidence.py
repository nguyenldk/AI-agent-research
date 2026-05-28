"""Developer-only evidence preview (Phase 4) — does not affect runs or scoring."""

from fastapi import APIRouter, Depends, Query

from app.auth.dependencies import require_preview_access
from app.core.config import Settings, get_settings
from app.retrieval.schemas import EvidenceRetrievalResult
from app.services.evidence_retrieval_service import EvidenceRetrievalService

router = APIRouter(prefix="/evidence", tags=["evidence"])


@router.get("/preview", response_model=EvidenceRetrievalResult, dependencies=[Depends(require_preview_access)])
def evidence_preview(
    ingredient: str = Query(..., min_length=1, description="Ingredient name to preview"),
    limit: int = Query(10, ge=1, le=25),
    settings: Settings = Depends(get_settings),
) -> EvidenceRetrievalResult:
    """
    Preview normalized evidence sources for one ingredient.

    Respects RETRIEVAL_MODE (mock | disabled | live_optional).
    Does not create research runs or alter scoring.
    """
    service = EvidenceRetrievalService(settings)
    return service.retrieve_for_ingredient(ingredient, limit=limit)
