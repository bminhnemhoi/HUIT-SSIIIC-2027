"""Bộ theo dõi kết nối (F19 User Story 4, T020; AC-F19-03, AC-F19-14, research R7).

Mỗi nhịp dò một địa chỉ cấu hình. Ba lần lỗi liên tiếp thì hạ thẳng về OFFLINE qua đúng đường người dùng đổi chế độ
(``ModeService.change``: POL-013, so rồi đặt, nhật ký ``MODE:DOI`` kiểu ``tu_dong``), với tác nhân hệ thống
``mode-monitor``. Bộ theo dõi không bao giờ tự nâng: sau một khoảng dò thành công liên tục kể từ lần lỗi cuối, nó chỉ bật
cờ ``upgrade_suggested`` để giao diện hiện đề nghị; người chỉ huy hoặc quản trị bấm mới nâng.

Khi nào dò: chế độ khác OFFLINE; hoặc OFFLINE do chính bộ theo dõi hạ (để biết lúc có mạng lại). Người chọn OFFLINE, hay
khởi động ở OFFLINE theo cấu hình, thì không dò gì. Lời dò là ``HEAD`` không thân, không cookie, không khóa: nó là kết nối
ra ngoài duy nhất ở OFFLINE và không mang dữ liệu (FR-005).

Hàm dò và đồng hồ nhận từ ngoài vào (luật A5): kiểm thử và bản mô phỏng mất mạng của buổi diễn tập dùng hàm dò giả.
Khi ``simulated`` trả ``True``, lý do hạ chế độ ghi rõ là mô phỏng.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable

import httpx

from cuunan.config import OperatingMode
from cuunan.domain.enums import ActorKind
from cuunan.domain.state_machine import Actor
from cuunan.modes.state import ModeChangeRequest, ModeConflictError, ModeService, ModeSnapshot, ModeState
from cuunan.policy import PolicyViolationError

log = logging.getLogger(__name__)

MONITOR_ID = "mode-monitor"
MONITOR = Actor(ActorKind.SYSTEM, MONITOR_ID, None)
Probe = Callable[[], bool]


def http_probe(url: str, timeout_s: float, *, transport: httpx.BaseTransport | None = None) -> Probe:
    """Hàm dò bằng ``HEAD``: máy chủ trả lời (kể cả mã lỗi) là mạng thông; hết giờ, không phân giải được tên hay không
    kết nối được là mất mạng. Không đọc biến môi trường proxy hay tệp netrc (``trust_env=False``): không khóa nào đi kèm."""

    def probe() -> bool:
        try:
            with httpx.Client(
                timeout=timeout_s, follow_redirects=False, trust_env=False, transport=transport
            ) as client:
                client.head(url)
        except httpx.HTTPError:
            return False
        return True

    return probe


class ConnectivityMonitor:
    def __init__(
        self,
        service: ModeService,
        state: ModeState,
        probe: Probe,
        *,
        clock: Callable[[], float] = time.monotonic,
        failures: int = 3,
        stable_s: float = 600.0,
        on_suggestion: Callable[[bool], None] = lambda _: None,
        simulated: Callable[[], bool] = lambda: False,
    ) -> None:
        if failures < 1:
            raise ValueError("failures phải ≥ 1")
        self._service, self._state, self._probe, self._clock = service, state, probe, clock
        self._threshold, self._stable_s, self._on_suggestion = failures, stable_s, on_suggestion
        self._simulated = simulated
        self._lock = threading.Lock()  # một nhịp dò tại một thời điểm
        self._failures = 0
        self._last_failure: float | None = None

    @property
    def failures(self) -> int:
        """Số lần dò lỗi liên tiếp hiện tại."""
        return self._failures

    def reset_failures(self) -> None:
        """Đếm lại từ đầu khi nguồn kết quả dò đổi (bật, tắt mô phỏng): lỗi giả và lỗi thật không cộng dồn."""
        with self._lock:
            self._failures = 0

    def watching(self) -> bool:
        snap = self._state.get()
        return snap.mode != OperatingMode.OFFLINE or self._lowered_by_me(snap)

    def step(self) -> None:
        """Một nhịp: dò nếu cần, rồi hạ chế độ hoặc bật, tắt đề nghị nâng. Không ném lỗi ra vòng lặp nền."""
        with self._lock:
            if not self.watching():
                self._failures, self._last_failure = 0, None
                return
            ok = self._safe_probe()
            now = self._clock()
            snap = self._state.get()  # đọc sau lời dò: người có thể đã đổi chế độ trong lúc chờ mạng
            if ok:
                self._failures = 0
                if self._lowered_by_me(snap) and snap.mode == OperatingMode.OFFLINE:
                    since = self._last_failure if self._last_failure is not None else now
                    self._last_failure = since
                    if now - since >= self._stable_s:
                        self._suggest(snap, True)
                return
            self._failures += 1
            self._last_failure = now
            if snap.upgrade_suggested:
                self._suggest(snap, False)  # mạng lại mất trước khi người bấm nâng: rút đề nghị
            if self._failures >= self._threshold and snap.mode != OperatingMode.OFFLINE:
                self._lower(snap)

    def _safe_probe(self) -> bool:
        try:
            return bool(self._probe())
        except Exception:  # hàm dò hỏng cũng là không biết có mạng: tính như một lần lỗi
            log.warning("hàm dò kết nối lỗi; tính như mất mạng", exc_info=True)
            return False

    def _lowered_by_me(self, snap: ModeSnapshot) -> bool:
        return snap.changed_by == f"system:{MONITOR_ID}"

    def _lower(self, snap: ModeSnapshot) -> None:
        reason = f"{self._failures} lần dò kết nối lỗi liên tiếp"
        if self._simulated():
            reason += " (mô phỏng diễn tập)"
        req = ModeChangeRequest(from_mode=snap.mode, to_mode=OperatingMode.OFFLINE, reason=reason)
        try:
            self._service.change(req, MONITOR, kind="tu_dong")
        except ModeConflictError:
            # Người vừa đổi chế độ: không ghi đè. Giữ số lần lỗi, nhịp lỗi kế tiếp hạ từ chế độ mới.
            log.info("bộ theo dõi kết nối nhường lệnh đổi chế độ vừa có của người dùng")
            return
        except PolicyViolationError:
            log.error("POL-013 chặn bộ theo dõi kết nối hạ chế độ")
            return
        self._failures = 0

    def _suggest(self, snap: ModeSnapshot, value: bool) -> None:
        if self._state.set_upgrade_suggested(snap, value):
            self._on_suggestion(value)
