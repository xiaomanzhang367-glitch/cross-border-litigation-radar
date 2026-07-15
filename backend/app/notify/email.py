"""Async email sender. Uses aiosmtplib when SMTP_HOST is set; otherwise prints
the email body to stdout (dev mode). Never raises on send failure — returns a
status dict so callers can log / retry."""
from __future__ import annotations

import asyncio
import logging
from email.message import EmailMessage

from app.config import get_settings

logger = logging.getLogger(__name__)


async def send_email(to: str, subject: str, body: str, html: str | None = None) -> dict:
    settings = get_settings()
    if not settings.smtp_host:
        # Dev fallback: print instead of sending. Also lets the caller assert on stdout.
        divider = "-" * 60
        print(divider)
        print(f"[DEV EMAIL] to: {to}")
        print(f"[DEV EMAIL] subject: {subject}")
        print(f"[DEV EMAIL] body:\n{body}")
        print(divider)
        logger.info("SMTP not configured; email printed to console.")
        return {"delivered": False, "reason": "smtp_not_configured", "mode": "console"}

    msg = EmailMessage()
    msg["From"] = settings.smtp_from
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    if html:
        msg.add_alternative(html, subtype="html")

    try:
        import aiosmtplib

        await aiosmtplib.send(
            msg,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_user or None,
            password=settings.smtp_password or None,
            start_tls=True,
        )
        return {"delivered": True, "mode": "smtp"}
    except Exception as e:
        logger.exception("SMTP send failed: %s", e)
        return {"delivered": False, "reason": str(e), "mode": "smtp"}


def send_email_sync(to: str, subject: str, body: str, html: str | None = None) -> dict:
    """Blocking wrapper for sync callers (e.g. scheduler jobs)."""
    return asyncio.run(send_email(to, subject, body, html))
