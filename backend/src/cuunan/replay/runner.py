"""Trình phát lại thảm họa: bơm tin của kịch bản vào hệ thống theo đúng nhịp thời gian thật.

Đồng hồ của hệ thống được đặt theo giờ của kịch bản (19/11/2025 ...), nên thời gian chờ,
cảnh báo P1 quá hạn (I4) và chuyển STALE (I5) diễn ra đúng như trong sự kiện. Bắt đầu và dừng một buổi
phát lại (``start``/``stop``) được ghi vào nhật ký kèm người yêu cầu; ``run_sync`` (CLI, đánh giá) thì không.

Mỗi lúc chỉ có một luồng phát lại: các lệnh điều khiển đi qua một khóa, mỗi lần chạy có cờ dừng riêng, và lần
chạy mới bị từ chối cho tới khi luồng cũ kết thúc hẳn (có thể đang xử lý nốt một tin chậm); trong lúc đó trạng thái
báo ``stopping`` (màn Diễn tập hiện "chưa dừng xong").

Phát lại bị từ chối trước khi đụng vào bất cứ gì khi bàn trực đã có tin, hoặc khi nhật ký hiện tại đã có bản ghi muộn
hơn giờ gốc của kịch bản (F04 AC-F04-11): đồng hồ hệ thống lùi về giờ kịch bản thì thời điểm trong nhật ký sẽ lùi. Dòng
sổ sách của chuỗi và của trình phát (``LEDGER:*``, ``DEMO_RESET*``, ``REPLAY:*``) không tính: chuỗi mới sau khi làm mới
dữ liệu demo mở bằng ``LEDGER:CHUOI_MOI`` mang giờ máy.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime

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
    # Đã được bảo dừng nhưng luồng phát còn xử lý nốt một tin (``running`` vẫn đúng). Trường thêm sau, để cuối.
    stopping: bool = False


# Dòng sổ sách không mang giờ của dữ liệu: không tính khi xét đồng hồ lùi (xem docstring của mô-đun).
_BOOKKEEPING_PREFIXES = ("LEDGER:", "DEMO_RESET", "REPLAY:")


@dataclass(frozen=True, slots=True)
class Arrival:
    """Ảnh chụp sự vụ chứa một tin, ngay sau khi tin đó được xử lý (F04 T025): bộ chấm dùng để chấm mức lúc tin đến."""

    level: str | None  # mức của sự vụ (``Priority``), ``None`` khi chưa xếp
    abstained: bool = False
    credibility: float = 0.0


class ReplayConflictError(RuntimeError):
    """Lệnh điều khiển diễn tập không làm được lúc này (API trả 409); thông điệp nói cần làm gì."""


class ReplayRunner:
    def __init__(self, center: CommandCenter, *, stop_timeout_s: float = 5.0) -> None:
        self.center = center
        self.status = ReplayStatus()
        self._ctl = threading.Lock()  # bắt đầu, dừng, làm mới không chen nhau
        self._stop = threading.Event()  # cờ dừng của lần chạy hiện tại; mỗi lần chạy một cờ mới
        self._thread: threading.Thread | None = None
        self._sim_now: datetime | None = None
        self._stop_timeout_s = stop_timeout_s
        # Mức của sự vụ ngay sau từng tin, theo mã tin kịch bản (F04 T025). Làm mới ở mỗi lượt phát.
        self.arrivals: dict[str, Arrival] = {}

    def _busy(self) -> bool:
        """Còn luồng phát lại: đang chạy, hoặc đã được bảo dừng nhưng còn xử lý nốt một tin."""
        return self.status.running or (self._thread is not None and self._thread.is_alive())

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
        with self._ctl:
            if self._busy():
                raise ReplayConflictError(
                    "Lượt phát cũ chưa dừng xong, đang xử lý nốt một tin; thử lại sau vài giây"
                    if self._stop.is_set()
                    else "đang phát lại một kịch bản khác"
                )
            self._prepare(scenario, limit, speed)
            # Ghi trước khi luồng phát chạy, nên dòng này luôn đứng trước tin đầu tiên của kịch bản trong nhật ký.
            self._record("REPLAY:BAT_DAU", requested_by)
            self._stop = stop = threading.Event()
            self._thread = threading.Thread(
                target=self._loop, args=(scenario, stop), name="replay", daemon=True
            )
            self._thread.start()

    def stop(self, requested_by: Actor | None = None) -> None:
        """Bảo luồng phát dừng trước tin kế tiếp và chờ tối đa ``stop_timeout_s``.

        Một tin đang xử lý dở (LLM chậm) được làm xong; trong lúc đó ``status.running`` và ``status.stopping`` cùng
        đúng ("chưa dừng xong") và ``start`` bị từ chối, nên không bao giờ có hai luồng phát. Luồng phát tự xóa cả hai
        khi ngừng hẳn. ``REPLAY:DUNG`` ghi một lần cho mỗi buổi phát lại.
        """
        with self._ctl:
            first_request = self.status.running and not self._stop.is_set()
            self._stop.set()
            thread = self._thread
            if thread is not None and thread.is_alive():
                self.status.stopping = True  # đặt trước khi chờ: luồng ngừng giữa chừng thì chính nó xóa cờ
                thread.join(timeout=self._stop_timeout_s)
            if thread is None or not thread.is_alive():
                self.status.running = False
                self.status.stopping = False
            if first_request:
                self._record("REPLAY:DUNG", requested_by)

    def reset_demo(self, requested_by: Actor) -> str:
        """Làm mới dữ liệu demo (hợp đồng C4) khi không có buổi phát lại nào; trả ``boot_id`` mới.

        Đi qua cùng khóa điều khiển, nên không buổi phát lại nào bắt đầu giữa chừng.
        """
        with self._ctl:
            if self._busy():
                self.center.authorize_reset(requested_by)  # không đủ quyền: 403 và có nhật ký, trước 409
                raise ReplayConflictError(
                    "Đang phát lại kịch bản: dừng phát lại trước khi làm mới dữ liệu demo"
                )
            boot_id = self.center.reset_demo(requested_by)
            self.status = ReplayStatus()
            self._sim_now = None
            return boot_id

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
        # Kịch bản cần bàn trực trống: tin của nó sẽ gộp vào sự vụ đang có, và đồng hồ lùi về giờ kịch bản (r6).
        store = self.center.store
        if store.incidents or store.messages:
            raise ReplayConflictError(
                f"Bàn trực đang có {len(store.incidents)} sự vụ ({len(store.messages)} tin) từ trước. "
                "Bấm “Làm mới dữ liệu demo” rồi phát lại, để tin của kịch bản không bị gộp vào sự vụ cũ."
            )
        self._refuse_backward_clock(scenario)
        self._sim_now = scenario.base_time
        self.arrivals = {}
        self.center.set_clock(self._clock)
        total = len(scenario.messages) if limit is None else min(limit, len(scenario.messages))
        self.status = ReplayStatus(
            scenario.scenario_id, True, 0, total, speed, scenario.base_time.isoformat()
        )
        self.center.store.emit("replay", scenario.base_time, {"event": "start", **self.status.__dict__})

    def _refuse_backward_clock(self, scenario: Scenario) -> None:
        """Từ chối khi nhật ký hiện tại có bản ghi muộn hơn giờ gốc của kịch bản (kho trống, ví dụ máy chủ khởi động
        lại với nhật ký ghi ra tệp). Làm mới dữ liệu demo cất chuỗi cũ và mở chuỗi mới, sau đó phát được."""
        base = scenario.base_time
        latest = None
        for entry in self.center.ledger:
            if entry.action.startswith(_BOOKKEEPING_PREFIXES):
                continue
            at = entry.at if entry.at.tzinfo is not None else entry.at.replace(tzinfo=UTC)
            if at > base and (latest is None or at > latest[0]):
                latest = (at, entry.action)
        if latest is None:
            return
        at, action = latest
        raise ReplayConflictError(
            f"Nhật ký đã có bản ghi lúc {at.astimezone(base.tzinfo):%H:%M %d/%m/%Y} ({action}), muộn hơn giờ gốc "
            f"{base:%H:%M %d/%m/%Y} của kịch bản: phát lại sẽ làm đồng hồ lùi. "
            "Bấm “Làm mới dữ liệu demo” (nhật ký cũ được cất nguyên vẹn) rồi phát lại."
        )

    def _loop(self, scenario: Scenario, stop: threading.Event) -> None:
        t0 = time.monotonic()
        for m in scenario.messages[: self.status.total]:
            wait = m.t_offset_s / self.status.speed - (time.monotonic() - t0)
            if stop.wait(max(wait, 0.0)):  # kiểm cờ dừng trước mỗi tin, kể cả khi tốc độ cao không phải chờ
                break
            self._send(scenario, m)
        self.status.running = False
        self.status.stopping = False
        self.center.store.emit("replay", self._clock(), {"event": "end", **self.status.__dict__})

    def _snapshot(self, result: object) -> Arrival:
        """Đọc mức của sự vụ chứa tin vừa xử lý. Không bao giờ ném lỗi: ảnh chụp không được làm hỏng lượt phát."""
        msg_id = getattr(result, "msg_id", None)  # cổng giả trong kiểm thử có thể trả None
        store = self.center.store
        with store.lock:
            iid = store.msg_to_incident.get(msg_id) if msg_id else None
            inc = store.incidents.get(iid or getattr(result, "incident_id", None) or "")
            triage = inc.triage if inc else None
            return Arrival(
                triage.category.value if triage else None,
                bool(triage and triage.abstained),
                inc.credibility if inc else 0.0,
            )

    def _send(self, scenario: Scenario, m) -> None:  # type: ignore[no-untyped-def]
        self._sim_now = scenario.at(m)
        self.status.scenario_time = self._sim_now.isoformat()
        try:
            res = self.center.ingest(
                m.text, m.channel, self._sim_now, sender_kind=m.sender_kind, source_ref=m.msg_id
            )
            self.center.tick()
        except Exception as exc:  # một tin lỗi không được làm dừng cả buổi diễn tập
            self.status.errors.append(f"{m.msg_id}: {type(exc).__name__}: {exc}")
        else:
            self.arrivals[m.msg_id] = self._snapshot(res)
        self.status.sent += 1
