"""Kho dữ liệu trong bộ nhớ cho GĐ0 (demo, kiểm thử). Giao diện giữ ổn định để thay bằng
Postgres + PostGIS + pgvector ở GĐ1 (ADR-0005; lược đồ ở ``infra/db/schema.sql``).
"""

from __future__ import annotations

import threading
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from cuunan.domain.models import CitizenMessage, DispatchPlan, Incident, RawMessage, Team


@dataclass(frozen=True, slots=True)
class Event:
    seq: int
    kind: str  # incident.upserted | plan.proposed | plan.decided | outbox | alert | replay
    at: datetime
    data: dict[str, Any]


@dataclass
class MemoryStore:
    messages: dict[str, RawMessage] = field(default_factory=dict)
    msg_to_incident: dict[str, str] = field(default_factory=dict)
    incidents: dict[str, Incident] = field(default_factory=dict)
    teams: dict[str, Team] = field(default_factory=dict)
    plans: dict[str, DispatchPlan] = field(default_factory=dict)
    tickets: dict[str, str] = field(default_factory=dict)  # ticket_code → incident_id
    outbox: list[CitizenMessage] = field(default_factory=list)
    alerts_sent: set[str] = field(default_factory=set)
    _events: deque[Event] = field(default_factory=lambda: deque(maxlen=5000))
    _seq: int = 0
    lock: threading.RLock = field(default_factory=threading.RLock)

    def emit(self, kind: str, at: datetime, data: dict[str, Any]) -> Event:
        with self.lock:
            self._seq += 1
            ev = Event(self._seq, kind, at, data)
            self._events.append(ev)
            return ev

    def events_since(self, seq: int) -> list[Event]:
        with self.lock:
            return [e for e in self._events if e.seq > seq]

    @property
    def last_seq(self) -> int:
        return self._seq

    def open_incidents(self) -> list[Incident]:
        return [i for i in self.incidents.values() if i.state.value not in {"RESOLVED"}]
