"""Pilot CSV upload — storage only until Phase 4."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth.dependencies import require_pilot_upload
from app.db.models import ResearchRun
from app.db.session import get_db
from app.services.pilot_import import import_pilot_csv

router = APIRouter(prefix="/runs", tags=["pilot"])


@router.post("/{run_id}/pilot-upload", dependencies=[Depends(require_pilot_upload)])
async def upload_pilot_csv(
    run_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    run = db.get(ResearchRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    content = await file.read()
    try:
        result = import_pilot_csv(db, run_id, content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return result
