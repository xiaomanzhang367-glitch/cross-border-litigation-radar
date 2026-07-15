"""Skeleton endpoint — real generator lives in app/service_defect/ (Task #9)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload

from app.deps import get_db
from app.models import Docket
from app.schemas import ServiceDefectChecklistOut

router = APIRouter(prefix="/api/dockets", tags=["service_defect"])


@router.get("/{docket_id}/service-defect-checklist", response_model=ServiceDefectChecklistOut)
def get_checklist(docket_id: int, db: Session = Depends(get_db)) -> ServiceDefectChecklistOut:
    from app.service_defect.checklist import build_checklist  # deferred until Task #9

    docket = (
        db.query(Docket)
        .options(selectinload(Docket.parties), selectinload(Docket.china_signal))
        .filter_by(id=docket_id)
        .one_or_none()
    )
    if not docket:
        raise HTTPException(status_code=404, detail="docket not found")
    return build_checklist(docket)
