"""Lead store.

Abstraction first — the demo ships an in-process store so the live
deployment needs zero infra. Production swaps in PostgreSQL/MySQL by
implementing this same `LeadStore` interface; no call-site changes.

Recommended production schema (in the handover):
  leads(id pk, created_at, source, name, email, phone, raw jsonb,
         score int, category text, intent text, status text,
         notified bool) — one table, index on (status, created_at).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class Lead:
    id: str
    source: str
    name: str
    email: str
    phone: str
    message: str
    raw: dict = field(default_factory=dict)
    score: int = 0
    category: str = ""
    intent: str = ""
    status: str = "new"  # new -> qualified -> notified
    notified: bool = False
    created_at: float = field(default_factory=time.time)


class LeadStore(Protocol):
    def add(self, lead: Lead) -> None: ...
    def all(self) -> list[Lead]: ...
    def get(self, lead_id: str) -> Lead | None: ...


class InMemoryStore:
    def __init__(self) -> None:
        self._d: dict[str, Lead] = {}

    def add(self, lead: Lead) -> None:
        self._d[lead.id] = lead

    def all(self) -> list[Lead]:
        return sorted(self._d.values(), key=lambda x: x.created_at, reverse=True)

    def get(self, lead_id: str) -> Lead | None:
        return self._d.get(lead_id)


# Swap this line for PostgresStore(...) in production.
store: LeadStore = InMemoryStore()
