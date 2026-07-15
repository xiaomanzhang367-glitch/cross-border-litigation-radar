"""Feishu / WeCom webhook stubs. Returns explicit error dict when URL not set."""
from __future__ import annotations

import logging

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


def _post_json(url: str, payload: dict) -> dict:
    try:
        r = httpx.post(url, json=payload, timeout=10.0)
        r.raise_for_status()
        return {"delivered": True, "status": r.status_code, "resp": r.text[:500]}
    except httpx.HTTPError as e:
        logger.warning("Webhook POST failed: %s", e)
        return {"delivered": False, "reason": str(e)}


def send_feishu(title: str, body: str) -> dict:
    url = get_settings().feishu_webhook_url
    if not url:
        return {
            "delivered": False,
            "reason": "FEISHU_WEBHOOK_URL not set — see HUMAN_TODO [H04]",
        }
    return _post_json(url, {"msg_type": "text", "content": {"text": f"{title}\n\n{body}"}})


def send_wecom(title: str, body: str) -> dict:
    url = get_settings().wecom_webhook_url
    if not url:
        return {
            "delivered": False,
            "reason": "WECOM_WEBHOOK_URL not set — see HUMAN_TODO [H04]",
        }
    return _post_json(
        url,
        {"msgtype": "text", "text": {"content": f"{title}\n\n{body}"}},
    )
