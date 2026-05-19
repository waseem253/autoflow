"""Notifications — owner email + Slack-style channel post.

Both are isolated behind this module so the pipeline never touches a
provider directly. Without credentials they dry-run log, so the demo and
tests run end-to-end with zero setup. Hot/qualified leads notify; spam
and low-score leads are stored silently (no alert fatigue).
"""
from __future__ import annotations

import os

import httpx

from .store import Lead


def _summary(lead: Lead) -> str:
    return (
        f"New {lead.category.upper()} lead — score {lead.score}\n"
        f"{lead.name} <{lead.email}> via {lead.source}\n"
        f"Intent: {lead.intent}\n"
        f"\"{lead.message[:160]}\""
    )


def _slack(text: str) -> str:
    url = os.environ.get("SLACK_WEBHOOK_URL")
    if not url:
        print(f"[slack:dry-run]\n{text}")
        return "dry-run"
    try:
        r = httpx.post(url, json={"text": text}, timeout=10)
        return "sent" if r.is_success else f"err:{r.status_code}"
    except Exception:
        return "error"


def _email(subject: str, body: str) -> str:
    to = os.environ.get("OWNER_EMAIL")
    key = os.environ.get("RESEND_API_KEY")
    if not to or not key:
        print(f"[email:dry-run] -> {to}\n{subject}\n{body}")
        return "dry-run"
    try:
        r = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {key}"},
            json={"from": "leads@autoflow.app", "to": to, "subject": subject, "text": body},
            timeout=15,
        )
        return "sent" if r.is_success else f"err:{r.status_code}"
    except Exception:
        return "error"


def notify_if_qualified(lead: Lead) -> dict | None:
    """Returns the routing result, or None if intentionally not notified."""
    if lead.category in ("spam",) or lead.score < 40:
        return None
    text = _summary(lead)
    return {
        "email": _email(f"[{lead.category}] lead — {lead.name} ({lead.score})", text),
        "slack": _slack(text),
    }
