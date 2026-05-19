"""The AI qualification agent.

Integrates an OpenAI agent (their stated stack) to read a raw inbound
lead and return structured fields: score 0-100, category, intent, and a
one-line reason. Falls back to a deterministic rule-based qualifier when
no OPENAI_API_KEY is set, so the live demo always works and is testable
offline. Same output shape either way.
"""
from __future__ import annotations

import json
import os
import re

SYSTEM = (
    "You qualify inbound business leads. Return STRICT JSON only: "
    '{"score": int 0-100, "category": one of '
    '["hot","warm","cold","spam","support"], "intent": short phrase, '
    '"reason": one sentence}. Score reflects buying intent + fit.'
)


def qualify(name: str, email: str, message: str, source: str) -> dict:
    key = os.environ.get("OPENAI_API_KEY")
    if key:
        try:
            return _openai(key, name, email, message, source)
        except Exception:
            pass  # never block the pipeline on the model
    return _fallback(name, email, message, source)


def _openai(key: str, name: str, email: str, message: str, source: str) -> dict:
    from openai import OpenAI

    client = OpenAI(api_key=key)
    user = (
        f"Source: {source}\nName: {name}\nEmail: {email}\n"
        f"Message: {message}"
    )
    resp = client.chat.completions.create(
        model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user},
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )
    data = json.loads(resp.choices[0].message.content or "{}")
    return _normalize(data, source="openai")


# Deterministic fallback — transparent heuristics, good enough to demo.
_HOT = re.compile(r"\b(buy|purchase|pricing|quote|demo|urgent|asap|budget|ready)\b", re.I)
_SUPPORT = re.compile(r"\b(help|issue|bug|broken|refund|cancel|complaint)\b", re.I)
_SPAM = re.compile(r"\b(seo services|backlinks|crypto|loan|http://|https://)\b", re.I)


def _fallback(name: str, email: str, message: str, source: str) -> dict:
    m = message or ""
    if _SPAM.search(m) or not re.match(r"[^@]+@[^@]+\.[^@]+", email or ""):
        return _normalize(
            {"score": 5, "category": "spam", "intent": "low-quality / spam",
             "reason": "Spammy content or invalid email."}, "fallback")
    if _SUPPORT.search(m):
        return _normalize(
            {"score": 35, "category": "support", "intent": "existing-customer support",
             "reason": "Message reads as a support request, not a new lead."}, "fallback")
    score = 45
    if _HOT.search(m):
        score += 35
    if len(m) > 120:
        score += 10
    if source.lower() in ("referral", "demo-request", "pricing-page"):
        score += 10
    score = min(95, score)
    cat = "hot" if score >= 75 else "warm" if score >= 50 else "cold"
    return _normalize(
        {"score": score, "category": cat,
         "intent": "inbound enquiry",
         "reason": f"Heuristic score {score} from message intent + source."},
        "fallback")


def _normalize(d: dict, source: str) -> dict:
    cats = {"hot", "warm", "cold", "spam", "support"}
    cat = str(d.get("category", "warm")).lower()
    return {
        "score": max(0, min(100, int(d.get("score", 0) or 0))),
        "category": cat if cat in cats else "warm",
        "intent": str(d.get("intent", "")).strip()[:80] or "inbound enquiry",
        "reason": str(d.get("reason", "")).strip()[:200],
        "engine": source,
    }
