"""Trình phát lại thảm họa: bơm tin của kịch bản vào hệ thống theo đúng nhịp thời gian thật.

Đồng hồ của hệ thống được đặt theo giờ của kịch bản (19/11/2025 ...), nên thời gian chờ,
cảnh báo P1 quá hạn (I4) và chuyển STALE (I5) diễn ra đúng như trong sự kiện. Bắt đầu và dừng một buổi
phát lại (``start``/``stop``) được ghi vào nhật ký kèm người yêu cầu; ``run_sync`` (CLI, đánh giá) thì không.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from datetime import datetime

from cuunan.domain.state_machine import SYSTEM, Actor
from cuunan.replay.scenario import Scenario
from cuunan.service.center import CommandCenter


@dataclass
class ReplayStatus:
    scenario_id: str | None = None
    running: bool = False
    sent: int = 0
    total: int = 0
    speed: float = 0.0
    scenario_time: str | None = None
    errors: list[str] = field(default_factory=list)


class ReplayRunner:
    def __init__(self, center: CommandCenter) -> None:
        self.center = center
        self.status = ReplayStatus()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._sim_now: datetime | None = None

    def _clock(self) -> datetime:
        assert self._sim_now is not None
        return self._sim_now

    def run_sync(self, scenario: Scenario, limit: int | None = None) -> ReplayStatus:
        """Chạy hết (không ngủ) — dùng cho kiểm thử, đánh giá, làm nóng bộ đệm LLM."""
        self._prepare(scenario, limit, speed=0.0)
        for m in scenario.messages[: self.status.total]:
            self._send(scenario, m)
        self.status.running = False
        return self.status

    def start(
        self,
        scenario: Scenario,
        speed: float = 600.0,
        limit: int | None = None,
        *,
        requested_by: Actor | None = None,
    ) -> None:
        if self.status.running:
            raise RuntimeError("đang phát lại một kịch bản khác")
        self._prepare(scenario, limit, speed)
        # Ghi trước khi luồng phát chạy, nên dòng này luôn đứng trước tin đầu tiên của kịch bản trong nhật ký.
        self._record("REPLAY:BAT_DAU", requested_by)
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, args=(scenario,), name="replay", daemon=True)
        self._thread.start()

    def stop(self, requested_by: Actor | None = None) -> None:
        was_running = self.status.running
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
        self.status.running = False
        if was_running:
            self._record("REPLAY:DUNG", requested_by)

    def _record(self, action: str, actor: Actor | None) -> None:
        who = actor or SYSTEM
        st = self.status
        self.center.ledger.append(
            actor_kind=who.kind,
            actor_id=who.actor_id,
            action=action,
            payload={
                "scenario_id": st.scenario_id,
                "speed": st.speed,
                "sent": st.sent,
                "total": st.total,
                "role": who.role.value if who.role else None,
            },
            at=self.center.now(),
        )

    def _prepare(self, scenario: Scenario, limit: int | None, speed: float) -> None:
        self._sim_now = scenario.base_time
        self.center.set_clock(self._clock)
        total = len(scenario.messages) if limit is None else min(limit, len(scenario.messages))
        self.status = ReplayStatus(
            scenario.scenario_id, True, 0, total, speed, scenario.base_time.isoformat()
        )
        self.center.store.emit("replay", scenario.base_time, {"event": "start", **self.status.__dict__})

    def _loop(self, scenario: Scenario) -> None:
        t0 = time.monotonic()
        for m in scenario.messages[: self.status.total]:
            wait = m.t_offset_s / self.status.speed - (time.monotonic() - t0)
            if wait > 0 and self._stop.wait(wait):
                break
            self._send(scenario, m)
        self.status.running = False
        self.center.store.emit("replay", self._clock(), {"event": "end", **self.status.__dict__})

    def _send(self, scenario: Scenario, m) -> None:  # type: ignore[no-untyped-def]
        self._sim_now = scenario.at(m)
        self.status.scenario_time = self._sim_now.isoformat()
        try:
            self.center.ingest(
                m.text, m.channel, self._sim_now, sender_kind=m.sender_kind, source_ref=m.msg_id
            )
            self.center.tick()
        except Exception as exc:  # một tin lỗi không được làm dừng cả buổi diễn tập
            self.status.errors.append(f"{m.msg_id}: {type(exc).__name__}: {exc}")
        self.status.sent += 1
