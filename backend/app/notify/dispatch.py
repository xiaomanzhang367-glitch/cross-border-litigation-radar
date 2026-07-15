"""Match dockets against watchlists → create alerts → notify.

The matcher is intentionally simple: for each active watchlist keyword,
substring match against docket.case_name and every party.name. If any hit,
create an Alert (idempotent per (watchlist_id, docket_id)) and dispatch.

Notification channels:
  1. Email (always attempted; prints to console in dev if SMTP not set).
  2. Feishu / WeCom (only if webhook configured).
"""
from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy.orm import Session, selectinload

from app.db import SessionLocal
from app.models import Alert, Docket, User, Watchlist
from app.notify.email import send_email_sync
from app.notify.webhook import send_feishu, send_wecom

logger = logging.getLogger(__name__)


def _match_docket_against_watchlist(docket: Docket, wl: Watchlist) -> str | None:
    kw = wl.keyword.strip().lower()
    if not kw:
        return None
    if docket.case_name and kw in docket.case_name.lower():
        return f"case name contains '{wl.keyword}'"
    for p in docket.parties:
        if kw in (p.name or "").lower():
            return f"party '{p.name}' matches '{wl.keyword}'"
    return None


def _format_email(alert: Alert, docket: Docket, user: User) -> tuple[str, str]:
    tier = alert.tier
    subject = f"[{tier}] 跨境司法风险预警：{docket.case_name[:80]}"
    body_lines = [
        f"Hi {user.display_name or user.email},",
        "",
        f"匹配到符合你关注列表的美国法院新案件：",
        "",
        f"  案件名: {docket.case_name}",
        f"  Docket#: {docket.docket_number or '—'}",
        f"  法院  : {docket.court.full_name if docket.court else '—'}",
        f"  立案  : {docket.date_filed.date() if docket.date_filed else '—'}",
        f"  风险等级: {tier}  (score={docket.risk_score.score if docket.risk_score else '—'})",
        f"  命中理由: {alert.matched_snippet}",
        "",
        "登录 http://localhost:5173/dockets/{did} 查看详情、生成送达瑕疵抗辩清单。".format(did=docket.id),
        "",
        "— Cross-Border Litigation Radar",
    ]
    return subject, "\n".join(body_lines)


def scan_and_dispatch(session: Session | None = None) -> dict[str, int]:
    counts = {"scanned": 0, "matches": 0, "alerts_new": 0, "notifications": 0}
    db = session or SessionLocal()
    own = session is None
    try:
        watchlists = (
            db.query(Watchlist)
            .filter_by(active=True)
            .options(selectinload(Watchlist.user))
            .all()
        )
        if not watchlists:
            return counts
        dockets = (
            db.query(Docket)
            .options(
                selectinload(Docket.parties),
                selectinload(Docket.court),
                selectinload(Docket.risk_score),
            )
            .all()
        )
        for docket in dockets:
            counts["scanned"] += 1
            for wl in watchlists:
                snippet = _match_docket_against_watchlist(docket, wl)
                if not snippet:
                    continue
                counts["matches"] += 1
                existing = (
                    db.query(Alert).filter_by(watchlist_id=wl.id, docket_id=docket.id).one_or_none()
                )
                if existing:
                    continue
                tier = docket.risk_score.tier if docket.risk_score else "LOW"
                alert = Alert(
                    watchlist_id=wl.id,
                    docket_id=docket.id,
                    tier=tier,
                    status="new",
                    matched_snippet=snippet,
                )
                db.add(alert)
                db.flush()
                counts["alerts_new"] += 1
                subject, body = _format_email(alert, docket, wl.user)
                res = send_email_sync(wl.user.email, subject, body)
                if res.get("delivered") or res.get("mode") == "console":
                    counts["notifications"] += 1
                # Fan-out to Feishu/WeCom only when URL configured; silently
                # return placeholder dict otherwise.
                send_feishu(subject, body)
                send_wecom(subject, body)
                alert.dispatched_at = datetime.utcnow()
                alert.status = "dispatched"
        db.commit()
    finally:
        if own:
            db.close()
    return counts
