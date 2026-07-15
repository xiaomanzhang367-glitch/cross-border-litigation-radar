from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import User, Watchlist
from app.schemas import WatchlistIn, WatchlistOut

router = APIRouter(prefix="/api/watchlists", tags=["watchlists"])


@router.get("", response_model=list[WatchlistOut])
def list_watchlists(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[WatchlistOut]:
    rows = db.query(Watchlist).filter_by(user_id=user.id).order_by(Watchlist.created_at.desc()).all()
    return [WatchlistOut.model_validate(r) for r in rows]


@router.post("", response_model=WatchlistOut, status_code=status.HTTP_201_CREATED)
def create_watchlist(
    payload: WatchlistIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WatchlistOut:
    wl = Watchlist(user_id=user.id, label=payload.label, keyword=payload.keyword, kind=payload.kind)
    db.add(wl)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="keyword already in your watchlist") from None
    db.refresh(wl)
    return WatchlistOut.model_validate(wl)


@router.delete("/{wl_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_watchlist(
    wl_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    wl = db.query(Watchlist).filter_by(id=wl_id, user_id=user.id).one_or_none()
    if not wl:
        raise HTTPException(status_code=404, detail="watchlist not found")
    db.delete(wl)
    db.commit()
