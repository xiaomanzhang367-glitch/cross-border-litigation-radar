from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload

from app.deps import get_current_user, get_db
from app.models import Alert, Docket, User, Watchlist
from app.schemas import (
    AlertOut,
    ChinaSignalOut,
    CourtOut,
    DocketListItem,
    RiskScoreOut,
)

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


def _alert_out(a: Alert) -> AlertOut:
    d = a.docket
    docket_item = None
    if d:
        docket_item = DocketListItem(
            id=d.id,
            docket_number=d.docket_number,
            case_name=d.case_name,
            nature_of_suit=d.nature_of_suit,
            date_filed=d.date_filed,
            court=CourtOut.model_validate(d.court) if d.court else None,
            china_signal=ChinaSignalOut.model_validate(d.china_signal) if d.china_signal else None,
            risk_score=RiskScoreOut.model_validate(d.risk_score) if d.risk_score else None,
        )
    return AlertOut(
        id=a.id,
        watchlist_id=a.watchlist_id,
        docket_id=a.docket_id,
        tier=a.tier,
        status=a.status,
        matched_snippet=a.matched_snippet,
        dispatched_at=a.dispatched_at,
        created_at=a.created_at,
        docket=docket_item,
    )


@router.get("", response_model=list[AlertOut])
def list_alerts(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[AlertOut]:
    rows = (
        db.query(Alert)
        .join(Watchlist)
        .filter(Watchlist.user_id == user.id)
        .options(
            selectinload(Alert.docket).selectinload(Docket.court),
            selectinload(Alert.docket).selectinload(Docket.china_signal),
            selectinload(Alert.docket).selectinload(Docket.risk_score),
        )
        .order_by(Alert.created_at.desc())
        .all()
    )
    return [_alert_out(a) for a in rows]


@router.post("/{alert_id}/read", response_model=AlertOut)
def mark_read(
    alert_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> AlertOut:
    a = (
        db.query(Alert)
        .join(Watchlist)
        .filter(Alert.id == alert_id, Watchlist.user_id == user.id)
        .one_or_none()
    )
    if not a:
        raise HTTPException(status_code=404, detail="alert not found")
    a.status = "read"
    db.commit()
    db.refresh(a)
    return _alert_out(a)
