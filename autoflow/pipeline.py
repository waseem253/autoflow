"""The lead automation pipeline — shared by the webhook and the demo form.

   inbound (webhook/API/form)
     -> normalize + validate
     -> AI agent qualifies (OpenAI, deterministic fallback)
     -> persist (abstracted store; Postgres/MySQL in prod)
     -> notify owner email + Slack if qualified (dry-run without creds)
   returns the structured, stored lead
"""
from __future__ import annotations

import time
from dataclasses import asdict

from .agent import qualify
from .notify import notify_if_qualified
from .store import Lead, store


def process_lead(payload: dict) -> dict:
    name = str(payload.get("name", "")).strip()[:120]
    email = str(payload.get("email", "")).strip()[:160]
    phone = str(payload.get("phone", "")).strip()[:40]
    message = str(payload.get("message", "")).strip()[:2000]
    source = str(payload.get("source", "webhook")).strip()[:40] or "webhook"

    lead = Lead(
        id="lead_" + format(int(time.time() * 1000) % 10_000_000, "x"),
        source=source,
        name=name or "(no name)",
        email=email,
        phone=phone,
        message=message,
        raw={k: payload[k] for k in payload if k not in ("name", "email", "phone", "message", "source")},
    )

    q = qualify(lead.name, lead.email, lead.message, lead.source)
    lead.score = q["score"]
    lead.category = q["category"]
    lead.intent = q["intent"]
    lead.status = "qualified"

    routed = notify_if_qualified(lead)
    if routed is not None:
        lead.notified = True
        lead.status = "notified"

    store.add(lead)

    out = asdict(lead)
    out["engine"] = q["engine"]
    out["reason"] = q["reason"]
    out["routed"] = routed
    return out
