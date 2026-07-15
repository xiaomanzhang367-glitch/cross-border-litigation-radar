from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import CaseLead, Docket, LawFirm, User
from app.schemas import CaseLeadOut, LawFirmIn, LawFirmOut

router = APIRouter(prefix="/api/law-firms", tags=["law_firms"])


@router.get("", response_model=list[LawFirmOut])
def list_firms(region: str | None = None, db: Session = Depends(get_db)) -> list[LawFirmOut]:
    q = db.query(LawFirm)
    if region:
        q = q.filter(LawFirm.region == region.upper())
    return [LawFirmOut.model_validate(f) for f in q.order_by(LawFirm.name).all()]


@router.post("", response_model=LawFirmOut, status_code=status.HTTP_201_CREATED)
def create_firm(payload: LawFirmIn, db: Session = Depends(get_db)) -> LawFirmOut:
    firm = LawFirm(**payload.model_dump())
    db.add(firm)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="law firm name already exists") from None
    db.refresh(firm)
    return LawFirmOut.model_validate(firm)


@router.get("/{firm_id}", response_model=LawFirmOut)
def get_firm(firm_id: int, db: Session = Depends(get_db)) -> LawFirmOut:
    f = db.query(LawFirm).filter_by(id=firm_id).one_or_none()
    if not f:
        raise HTTPException(status_code=404, detail="law firm not found")
    return LawFirmOut.model_validate(f)


@router.post("/{firm_id}/claim/{docket_id}", response_model=CaseLeadOut)
def claim_lead(
    firm_id: int,
    docket_id: int,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CaseLeadOut:
    firm = db.query(LawFirm).filter_by(id=firm_id).one_or_none()
    if not firm:
        raise HTTPException(status_code=404, detail="law firm not found")
    docket = db.query(Docket).filter_by(id=docket_id).one_or_none()
    if not docket:
        raise HTTPException(status_code=404, detail="docket not found")
    lead = (
        db.query(CaseLead).filter_by(docket_id=docket_id, law_firm_id=firm_id).one_or_none()
    )
    if lead:
        lead.status = "claimed"
    else:
        lead = CaseLead(docket_id=docket_id, law_firm_id=firm_id, status="claimed")
        db.add(lead)
    db.commit()
    db.refresh(lead)
    return CaseLeadOut.model_validate(lead)


@router.get("/{firm_id}/leads", response_model=list[CaseLeadOut])
def list_leads(firm_id: int, db: Session = Depends(get_db)) -> list[CaseLeadOut]:
    firm = db.query(LawFirm).filter_by(id=firm_id).one_or_none()
    if not firm:
        raise HTTPException(status_code=404, detail="law firm not found")
    rows = (
        db.query(CaseLead)
        .filter_by(law_firm_id=firm_id)
        .order_by(CaseLead.created_at.desc())
        .all()
    )
    return [CaseLeadOut.model_validate(r) for r in rows]
