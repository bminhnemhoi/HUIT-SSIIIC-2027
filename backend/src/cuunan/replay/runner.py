"""Trình phát lại thảm họa: bơm tin của kịch bản vào hệ thống theo đúng nhịp thời gian thật.

Đồng hồ của hệ thống được đặt theo giờ của kịch bản (19/11/2025 ...), nên thời gian chờ,
cảnh báo P1 quá hạn (I4) và chuyển STALE (I5) diễn ra đúng như trong sự kiện. Bắt đầu và dừng một buổi
phát lại (``start``/``stop``) được ghi vào nhật ký kèm người yêu cầu; ``run_sync`` (CLI, đánh giá) thì không.

Mỗi lúc chỉ có một luồng phát lại: các lệnh điều khiển đi qua một khóa, mỗi lần chạy có cờ dừng riêng, và lần
chạy mới bị từ chối cho tới khi luồng cũ kết thúc hẳn (có thể đang xử lý nốt một tin chậm); trong lúc đó trạng thái
báo ``stopping`` (màn Diễn tập hiện "chưa dừng xong").

Phát lại bị từ chối trước khi đụng vào bất cứ gì khi bàn trực đã có tin, hoặc khi nhật ký hiện tại đã có bản ghi muộn
hơn giờ gốc của kịch bản (F04 AC-F04-11): đồng hồ hệ thống lùi về giờ kịch bản thì thời điểm trong nhật ký sẽ lùi. Dòng
sổ sách của chuỗi, của trình phát, của lúc khởi động và của đăng nhập (``_BOOKKEEPING_PREFIXES``) không tính: chúng mang
giờ máy, ví dụ ``LEDGER:CHUOI_MOI`` mở chuỗi mới sau khi làm mới dữ liệu demo, ``RISK_SNAPSHOT_LOADED`` khi nạp lớp nguy
cơ (F22), hay ``AUTH:DANG_NHAP_SAI`` khi ai đó gõ sai mật khẩu trước buổi diễn.

GĐ1 (F04 US6): tạm dừng và chạy tiếp (AC-F04-20), tua tới một mốc giờ kịch bản (AC-F04-21), đồng hồ chạy tiếp 1x sau
tin cuối (AC-F04-22), độ trễ so với lịch (AC-F04-25). Lịch tính theo "giờ kịch bản đã phát": một mốc (giờ kịch bản,
thời điểm thực) đặt lại mỗi lần bắt đầu, chạy tiếp hay tua; tạm dừng thì giờ kịch bản đứng yên. Đồng hồ thực
(``monotonic``) và hàm chờ (``wait(cờ dừng, giây) -> đã dừng``) truyền vào được để kiểm thử không phải ngủ theo nhịp
kịch bản (F04 T011): hàm chờ giả tiến đồng hồ ảo thay vì ngủ. Mặc định chờ trên sự kiện đánh thức của trình phát, nên
lệnh dừng, tạm dừng và tua cắt ngang được lúc chờ.

Giữa hai tin, đồng hồ hệ thống cũng chạy theo lịch (24/12/2026): thao tác của người giữa hai tin mang giờ kịch bản ở
giữa hai tin đó, không phải giờ của tin vừa tiêm. Đồng hồ không bao giờ vượt giờ của tin chưa tiêm và không bao giờ
lùi; trong lúc một tin đang được xử lý thì đứng ở giờ của tin đó, nên kết quả xử lý tin không phụ thuộc máy nhanh hay
chậm. Dừng sớm cũng như phát hết: đồng hồ chạy tiếp 1x. ``run_sync`` không có lịch, đồng hồ chỉ nhảy theo tin như cũ.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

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
    # GĐ1 (F04 US6), thêm sau, để cuối
    paused: bool = False
    max_lag_s: float = 0.0  # tin trễ nhất so với lịch, giây thực (AC-F04-25)
    late_count: int = 0  # số tin trễ quá LATE_S


# [Mục tiêu] tin trễ quá mức này so với lịch thì được đếm (FR-025)
LATE_S = 1.0
# Luồng phát kiểm lại lịch ít nhất mỗi khoảng này, để lệnh tạm dừng, tua và đồng hồ thực giả trong kiểm thử có hiệu lực
POLL_S = 0.05


# Dòng sổ sách không mang giờ của dữ liệu: không tính khi xét đồng hồ lùi (xem docstring của mô-đun).
_BOOKKEEPING_PREFIXES = ("LEDGER:", "DEMO_RESET", "REPLAY:", "STORE:", "MODE:", "RISK_SNAPSHOT_", "AUTH:")


@dataclass(frozen=True, slots=True)
class Arrival:
    """Ảnh chụp sự vụ chứa một tin, ngay sau khi tin đó được xử lý (F04 T025): bộ chấm dùng để chấm mức lúc tin đến."""

    level: str | None  # mức của sự vụ (``Priority``), ``None`` khi chưa xếp
    abstained: bool = False
    credibility: float = 0.0


class ReplayConflictError(RuntimeError):
    """Lệnh điều khiển diễn tập không làm được lúc này (API trả 409); thông điệp nói cần làm gì."""


class ReplayRunner:
    def __init__(
        self,
        center: CommandCenter,
        *,
        stop_timeout_s: float = 5.0,
        monotonic: Callable[[], float] = time.monotonic,
        wait: Callable[[threading.Event, float], bool] | None = None,
    ) -> None:
        self.center = center
        self.status = ReplayStatus()
        self._ctl = threading.Lock()  # bắt đầu, dừng, làm mới, tạm dừng, tua không chen nhau
        self._stop = threading.Event()  # cờ dừng của lần chạy hiện tại; mỗi lần chạy một cờ mới
        self._thread: threading.Thread | None = None
        self._sim_now: datetime | None = None
        self._stop_timeout_s = stop_timeout_s
        self._mono = monotonic
        self._wait = wait or self._wait_for_wake
        self._wake = threading.Event()  # đánh thức luồng phát khi tạm dừng, chạy tiếp hay tua
        self._sched = threading.Lock()  # mốc lịch và trạng thái dừng, đọc bởi luồng phát
        self._anchor_offset = 0.0  # giờ kịch bản (giây từ giờ gốc) ở mốc
        self._anchor_t = 0.0  # thời điểm thực của mốc
        self._paused = False
        self._seek_offset: float | None = None  # tua: tiêm ngay mọi tin tới mốc này
        # (giờ kịch bản cuối, thời điểm thực) sau khi phát xong hay dừng sớm
        self._ended_at: tuple[datetime, float] | None = None
        # Giờ của tin đang xử lý hoặc tin kế tiếp chưa tiêm: đồng hồ không được vượt
        self._next_at: datetime | None = None
        self._shown: datetime | None = None  # giờ muộn nhất đã trả ra: đồng hồ không lùi
        self._base_time = datetime.now(UTC)  # giờ gốc của kịch bản đang phát; đặt lại ở mỗi lượt
        self._seek_target = self._base_time
        self._seek_from = 0
        self._seek_by: Actor | None = None
        # Mức của sự vụ ngay sau từng tin, theo mã tin kịch bản (F04 T025). Làm mới ở mỗi lượt phát.
        self.arrivals: dict[str, Arrival] = {}

    def _busy(self) -> bool:
        """Còn luồng phát lại: đang chạy, hoặc đã được bảo dừng nhưng còn xử lý nốt một tin."""
        return self.status.running or (self._thread is not None and self._thread.is_alive())

    def _clock(self) -> datetime:
        with self._sched:
            now = self._clock_locked()
            if self.status.speed > 0:
                self._shown = now
            return now

    def _clock_locked(self) -> datetime:
        assert self._sim_now is not None
        if self._ended_at is not None:  # AC-F04-22: sau tin cuối, chạy tiếp 1x từ giờ kịch bản cuối
            last, t_end = self._ended_at
            return last + timedelta(seconds=max(self._mono() - t_end, 0.0))
        if self.status.speed <= 0:  # ``run_sync``: không có lịch
            return self._sim_now
        now = max(self._sim_now, self._shown or self._sim_now)
        # Đang tiêm bù khi tua thì chưa nhảy tới mốc: tin trước mốc còn phải vào theo đúng giờ của nó
        if self._seek_offset is not None or self._next_at is None:
            return now
        planned = self._base_time + timedelta(seconds=self._offset_locked())
        return max(now, min(planned, self._next_at))

    def _offset_now(self) -> float:
        """Giờ kịch bản theo lịch (giây từ giờ gốc). Đứng yên khi tạm dừng."""
        with self._sched:
            return self._offset_locked()

    def _offset_locked(self) -> float:
        if self._paused or self.status.speed <= 0:
            return self._anchor_offset
        return self._anchor_offset + (self._mono() - self._anchor_t) * self.status.speed

    def _set_anchor(self, offset: float) -> None:
        with self._sched:
            self._anchor_offset, self._anchor_t = offset, self._mono()

    def pause(self, requested_by: Actor | None = None) -> None:
        """Tạm dừng (AC-F04-20): không tin nào được tiêm, giờ kịch bản đứng yên cho tới khi chạy tiếp."""
        with self._ctl:
            self._require_running()
            if self._paused:
                return
            offset = self._offset_now()
            with self._sched:
                self._anchor_offset, self._paused = offset, True
            self.status.paused = True
            self._record("REPLAY:TAM_DUNG", requested_by)
            self._emit_control("pause")
            self._wake.set()

    def resume(self, requested_by: Actor | None = None) -> None:
        """Chạy tiếp từ đúng giờ kịch bản lúc dừng: tin kế tiếp đến sau đúng khoảng còn lại."""
        with self._ctl:
            self._require_running()
            if not self._paused:
                return
            with self._sched:
                self._anchor_t, self._paused = self._mono(), False
            self.status.paused = False
            self._record("REPLAY:CHAY_TIEP", requested_by)
            self._emit_control("resume")
            self._wake.set()

    def seek(self, target: datetime, requested_by: Actor | None = None) -> None:
        """Tua tới ``target`` giờ kịch bản (AC-F04-21): tiêm ngay, theo thứ tự, mọi tin trước mốc chưa được tiêm, rồi
        phát tiếp từ mốc. Từ chối tua lùi. Đang tạm dừng thì vẫn dừng sau khi tua."""
        with self._ctl:
            self._require_running()
            base = self._base_time
            offset = (target - base).total_seconds()
            current = max(self._offset_now(), ((self._sim_now or base) - base).total_seconds())
            if offset < current:
                raise ReplayConflictError(
                    f"Không tua lùi được: giờ kịch bản đang là {base + timedelta(seconds=current):%H:%M %d/%m/%Y}"
                )
            with self._sched:
                self._seek_offset = offset
                self._anchor_offset, self._anchor_t = offset, self._mono()
                self._seek_from = self.status.sent
                self._seek_target = target
                self._seek_by = requested_by
            self._wake.set()

    def _require_running(self) -> None:
        if not self.status.running or self._stop.is_set():
            raise ReplayConflictError("Không có lượt phát lại nào đang chạy")

    def _emit_control(self, event: str) -> None:
        self.center.store.emit("replay", self.center.now(), {"event": event, **self.status.__dict__})

    def run_sync(self, scenario: Scenario, limit: int | None = None) -> ReplayStatus:
        """Chạy hết (không ngủ) — dùng cho kiểm thử, đánh giá, làm nóng bộ đệm LLM."""
        self._prepare(scenario, limit, speed=0.0)
        for m in scenario.messages[: self.status.total]:
            self._send(scenario, m)
        self.status.running = False
        self.center.mark_replay(scenario.scenario_id, running=False)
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

    def wait(self, timeout: float | None = None) -> bool:
        """Chờ luồng phát của ``start`` chạy hết (``cuunan-replay --speed``). Trả ``True`` khi luồng đã ngừng."""
        thread = self._thread
        if thread is not None:
            thread.join(timeout)
        return thread is None or not thread.is_alive()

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
                self.center.mark_replay(self.status.scenario_id, running=False)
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
            with self._sched:
                self._sim_now = self._shown = self._next_at = None
                self._ended_at = None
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
        with self._sched:
            self._sim_now = self._base_time = scenario.base_time
            self._shown = self._next_at = self._ended_at = None
            self._paused, self._seek_offset = False, None
            self._anchor_offset, self._anchor_t = 0.0, self._mono()
        self.arrivals = {}
        self.center.set_clock(self._clock)
        self.center.mark_replay(scenario.scenario_id, running=True)  # F17 R5: dữ liệu kịch bản là tổng hợp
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
        msgs = scenario.messages[: self.status.total]
        i = 0
        while i < len(msgs) and not stop.is_set():  # kiểm cờ dừng trước mỗi tin, kể cả khi không phải chờ
            m = msgs[i]
            with self._sched:
                self._next_at = scenario.at(m)
                seek = self._seek_offset
            if seek is not None and m.t_offset_s <= seek:
                self._send(scenario, m)  # tua: tiêm ngay, theo thứ tự; không tính vào độ trễ
                i += 1
                continue
            if seek is not None:
                self._finish_seek(scenario)
                continue
            due = self._offset_now()
            if due >= m.t_offset_s:
                self._note_lag((due - m.t_offset_s) / self.status.speed)
                self._send(scenario, m)
                i += 1
                continue
            with self._sched:
                paused = self._paused
            wait = POLL_S if paused else min((m.t_offset_s - due) / self.status.speed, POLL_S)
            self._wait(stop, max(wait, 0.0))
        with self._sched:
            pending_seek = self._seek_offset is not None
        if pending_seek and not stop.is_set():
            self._finish_seek(scenario)  # tua quá tin cuối
        with self._sched:  # phát hết hay dừng sớm: đồng hồ chạy tiếp 1x từ giờ đang chỉ
            self._ended_at = (self._clock_locked(), self._mono())
        self.status.running = False
        self.status.stopping = False
        self.status.paused = False
        self.center.mark_replay(scenario.scenario_id, running=False)
        self.center.store.emit("replay", self._clock(), {"event": "end", **self.status.__dict__})

    def _finish_seek(self, scenario: Scenario) -> None:
        """Sau khi tiêm xong các tin trước mốc tua: đồng hồ đặt ở mốc, ghi ``REPLAY:TUA``."""
        with self._sched:
            target, by, start = self._seek_target, self._seek_by, self._seek_from
            self._seek_offset = None
            if self._sim_now is None or target > self._sim_now:
                self._sim_now = target
        self.status.scenario_time = self._sim_now.isoformat() if self._sim_now else None
        who = by or SYSTEM
        self.center.ledger.append(
            actor_kind=who.kind,
            actor_id=who.actor_id,
            action="REPLAY:TUA",
            payload={
                "scenario_id": self.status.scenario_id,
                "to": target.isoformat(),
                "injected": self.status.sent - start,
                "role": who.role.value if who.role else None,
            },
            at=self.center.now(),
        )
        self._emit_control("seek")

    def _wait_for_wake(self, stop: threading.Event, seconds: float) -> bool:
        """Chờ mặc định: ngủ tối đa ``seconds`` giây hoặc tới khi có lệnh tạm dừng, chạy tiếp, tua hay dừng."""
        self._wake.wait(seconds)
        self._wake.clear()
        return stop.is_set()

    def _note_lag(self, lag_s: float) -> None:
        if lag_s > self.status.max_lag_s:
            self.status.max_lag_s = round(lag_s, 3)
        if lag_s > LATE_S:
            self.status.late_count += 1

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
        at = scenario.at(m)
        with self._sched:
            self._sim_now = at
        self.status.scenario_time = at.isoformat()
        extra = {"images": m.images} if m.images else {}  # F21 T040: tin không có tệp ảnh thì gọi y như trước
        try:
            res = self.center.ingest(
                m.text, m.channel, at, sender_kind=m.sender_kind, source_ref=m.msg_id, **extra
            )
            self.center.tick()
        except Exception as exc:  # một tin lỗi không được làm dừng cả buổi diễn tập
            self.status.errors.append(f"{m.msg_id}: {type(exc).__name__}: {exc}")
        else:
            self.arrivals[m.msg_id] = self._snapshot(res)
        self.status.sent += 1
