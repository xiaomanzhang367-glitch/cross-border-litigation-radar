from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.deps import get_db
from app.models import ChinaSignal, Court, Docket, Party, RiskScore
from app.schemas import (
    ChinaSignalOut,
    CourtOut,
    DocketDetail,
    DocketListItem,
    DocketListResponse,
    PartyOut,
    RiskScoreOut,
)

router = APIRouter(prefix="/api/dockets", tags=["dockets"])

VALID_TIERS = {"LOW", "MID", "HIGH", "CRITICAL"}


class StatsTierCount(BaseModel):
    tier: str
    count: int


class StatsSuitCount(BaseModel):
    label: str
    count: int


class StatsResponse(BaseModel):
    total: int
    china: int
    critical: int
    high: int
    filed_today: int
    avg_days_to_answer: float | None
    tiers: list[StatsTierCount]
    nature_of_suit: list[StatsSuitCount]


@router.get("/stats", response_model=StatsResponse)
def stats(db: Session = Depends(get_db)) -> StatsResponse:
    total = db.query(func.count(Docket.id)).scalar() or 0
    china = (
        db.query(func.count(Docket.id))
        .join(ChinaSignal)
        .filter(ChinaSignal.is_china.is_(True))
        .scalar()
        or 0
    )
    critical = (
        db.query(func.count(Docket.id))
        .join(RiskScore)
        .filter(RiskScore.tier == "CRITICAL")
        .scalar()
        or 0
    )
    high = (
        db.query(func.count(Docket.id))
        .join(RiskScore)
        .filter(RiskScore.tier == "HIGH")
        .scalar()
        or 0
    )
    today = datetime.utcnow().date()
    filed_today = (
        db.query(func.count(Docket.id))
        .filter(func.date(Docket.date_filed) == today)
        .scalar()
        or 0
    )
    now = datetime.utcnow()
    deadlines = (
        db.query(RiskScore.answer_deadline)
        .filter(RiskScore.answer_deadline.isnot(None))
        .filter(RiskScore.answer_deadline > now)
        .all()
    )
    if deadlines:
        avg_days = sum((d[0] - now).days for d in deadlines) / len(deadlines)
    else:
        avg_days = None

    tier_rows = (
        db.query(RiskScore.tier, func.count(RiskScore.id))
        .group_by(RiskScore.tier)
        .all()
    )
    tiers = [StatsTierCount(tier=t or "UNKNOWN", count=c) for t, c in tier_rows]

    suit_rows = (
        db.query(Docket.nature_of_suit, func.count(Docket.id))
        .group_by(Docket.nature_of_suit)
        .order_by(func.count(Docket.id).desc())
        .limit(6)
        .all()
    )
    nature = [StatsSuitCount(label=s or "Unknown", count=c) for s, c in suit_rows]

    return StatsResponse(
        total=total,
        china=china,
        critical=critical,
        high=high,
        filed_today=filed_today,
        avg_days_to_answer=round(avg_days, 1) if avg_days is not None else None,
        tiers=tiers,
        nature_of_suit=nature,
    )


def _to_list_item(d: Docket, defendant_count: int) -> DocketListItem:
    return DocketListItem(
        id=d.id,
        docket_number=d.docket_number,
        case_name=d.case_name,
        nature_of_suit=d.nature_of_suit,
        date_filed=d.date_filed,
        court=CourtOut.model_validate(d.court) if d.court else None,
        china_signal=ChinaSignalOut.model_validate(d.china_signal) if d.china_signal else None,
        risk_score=RiskScoreOut.model_validate(d.risk_score) if d.risk_score else None,
        defendant_count=defendant_count,
    )


@router.get("", response_model=DocketListResponse)
def list_dockets(
    china_only: bool = False,
    tier: str | None = Query(default=None),
    court: str | None = Query(default=None, description="CourtListener court id filter"),
    since_days: int | None = Query(default=None, ge=1, le=365),
    q: str | None = Query(default=None, description="case-name substring search"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> DocketListResponse:
    if tier and tier.upper() not in VALID_TIERS:
        raise HTTPException(status_code=422, detail=f"tier must be one of {sorted(VALID_TIERS)}")

    query = (
        db.query(Docket)
        .options(
            selectinload(Docket.court),
            selectinload(Docket.china_signal),
            selectinload(Docket.risk_score),
        )
    )
    if china_only:
        query = query.join(ChinaSignal).filter(ChinaSignal.is_china.is_(True))
    if tier:
        query = query.join(RiskScore).filter(RiskScore.tier == tier.upper())
    if court:
        query = query.join(Court, Docket.court_id == Court.id).filter(Court.courtlistener_id == court)
    if since_days:
        cutoff = datetime.utcnow() - timedelta(days=since_days)
        query = query.filter(Docket.date_filed >= cutoff)
    if q:
        query = query.filter(Docket.case_name.ilike(f"%{q}%"))

    total = query.with_entities(func.count(Docket.id)).scalar() or 0
    docket_rows = query.order_by(Docket.date_filed.desc().nulls_last()).offset(offset).limit(limit).all()

    if docket_rows:
        counts_rows = (
            db.query(Party.docket_id, func.count(Party.id))
            .filter(Party.docket_id.in_([d.id for d in docket_rows]))
            .filter(func.lower(func.coalesce(Party.party_type, "")).like("defendant%"))
            .group_by(Party.docket_id)
            .all()
        )
        counts = dict(counts_rows)
    else:
        counts = {}

    items = [_to_list_item(d, counts.get(d.id, 0)) for d in docket_rows]
    return DocketListResponse(total=total, items=items)


@router.get("/{docket_id}", response_model=DocketDetail)
def get_docket(docket_id: int, db: Session = Depends(get_db)) -> DocketDetail:
    d = (
        db.query(Docket)
        .options(
            selectinload(Docket.court),
            selectinload(Docket.parties).selectinload(Party.uscc_record),
            selectinload(Docket.china_signal),
            selectinload(Docket.risk_score),
        )
        .filter(Docket.id == docket_id)
        .one_or_none()
    )
    if not d:
        raise HTTPException(status_code=404, detail="docket not found")
    defendants = [p for p in d.parties if (p.party_type or "").lower().startswith("defendant")]
    return DocketDetail(
        id=d.id,
        docket_number=d.docket_number,
        case_name=d.case_name,
        nature_of_suit=d.nature_of_suit,
        date_filed=d.date_filed,
        court=CourtOut.model_validate(d.court) if d.court else None,
        china_signal=ChinaSignalOut.model_validate(d.china_signal) if d.china_signal else None,
        risk_score=RiskScoreOut.model_validate(d.risk_score) if d.risk_score else None,
        defendant_count=len(defendants),
        cause=d.cause,
        assigned_to_str=d.assigned_to_str,
        absolute_url=d.absolute_url,
        parties=[PartyOut.model_validate(p) for p in d.parties],
    )
