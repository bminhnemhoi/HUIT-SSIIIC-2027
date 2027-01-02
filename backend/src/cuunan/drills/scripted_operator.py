"""Người thao tác do kịch bản máy bấm (F35), để thử báo cáo sau diễn tập khi chưa có người ngồi trực.

Các khoảng thời gian dưới đây là ĐẦU VÀO do đội tự đặt, không phải số đo trên người. Mọi mã người bắt đầu bằng
``SCRIPT_PREFIX`` nên báo cáo luôn ghi "do kịch bản máy bấm". Chỉ dùng ở dòng lệnh, trên kho tạm trong bộ nhớ; không có
điểm API nào gọi tới đây.

Kịch bản đi qua đúng các lệnh mà bàn trực bấm, nên mọi luật vẫn áp dụng. Nó nhận mức hệ thống đã xếp, chọn P1 cho ca hệ
thống để người quyết, và không bao giờ hạ P1. Ca thiếu thông tin cần gọi lại thì kịch bản để yên, nên báo cáo vẫn có ca
chưa ai nhận. Đồng hồ là đồng hồ ảo: không ngủ, và mốc giờ của mỗi thao tác không phụ thuộc máy nhanh hay chậm.
"""

from __future__ import annotations

import heapq
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from cuunan.domain.enums import ActorKind, Priority, Role
from cuunan.domain.enums import IncidentState as S
from cuunan.domain.state_machine import Actor
from cuunan.drills.live import live_report
from cuunan.drills.report import SCRIPT_PREFIX, to_json, to_markdown
from cuunan.replay.runner import ReplayRunner
from cuunan.replay.scenario import Scenario
from cuunan.service import PlanDecision, ReviewDecision
from cuunan.service.center import CommandCenter

REASON_VI = "thao tác của kịch bản diễn tập"
DUTY = Actor(ActorKind.HUMAN, f"{SCRIPT_PREFIX}-truc-xa", Role.TRUC_XA)
COMMANDER = Actor(ActorKind.HUMAN, f"{SCRIPT_PREFIX}-chi-huy", Role.CHI_HUY)
TEAM = Actor(ActorKind.HUMAN, f"{SCRIPT_PREFIX}-doi", Role.DOI_TRUONG)


@dataclass(frozen=True, slots=True)
class Pace:
    """Giây thật của người thao tác, do đội tự đặt."""

    review_s: float = 45.0  # từ lúc có sự vụ mới tới lúc duyệt ở bàn trực
    propose_s: float = 30.0  # từ lúc duyệt tới lúc chỉ huy đề xuất phương án
    decide_s: float = 45.0  # từ lúc có phương án tới lúc duyệt
    accept_s: float = 30.0  # từ lúc duyệt tới lúc đội bấm Nhận
    finish_s: float = 1200.0  # từ lúc nhận tới lúc đội báo đã đưa người tới nơi an toàn


class ScriptedOperator:
    def __init__(self, center: CommandCenter, pace: Pace | None = None) -> None:
        self.center = center
        self.pace = pace or Pace()
        self.runner = ReplayRunner(center, monotonic=lambda: self._now, wait=self._advance)
        self.refused: list[str] = []  # lệnh không thực hiện được: loại lỗi và câu báo
        self._now = 0.0
        self._due: list[tuple[float, int, Callable[[], None]]] = []
        self._count = 0
        self._seen: set[str] = set()
        self._planning = False

    def play(self, scenario: Scenario, *, speed: float, limit: int | None = None) -> None:
        """Phát kịch bản theo nhịp ở ``speed``, thao tác xen giữa các tin, rồi làm nốt việc còn lại sau tin cuối."""
        self.runner.start(scenario, speed, limit, requested_by=COMMANDER)
        self.runner.wait()
        self._notice()
        while self._due:
            self._step(self._due[0][0])

    # ---- đồng hồ ảo
    def _advance(self, stop: threading.Event, seconds: float) -> bool:
        """Thay phép chờ của trình phát: đẩy đồng hồ tới tin kế tiếp, hoặc tới thao tác tới hạn sớm hơn."""
        self._notice()
        until = self._now + seconds
        self._step(min(until, self._due[0][0]) if self._due else until)
        return stop.is_set()

    def _step(self, until: float) -> None:
        self._now = max(self._now, until)
        while self._due and self._due[0][0] <= self._now:
            _, _, action = heapq.heappop(self._due)
            try:
                action()
            except Exception as exc:  # một lệnh bị từ chối không được làm dừng cả buổi
                self.refused.append(f"{type(exc).__name__}: {exc}")

    def _after(self, seconds: float, action: Callable[[], None]) -> None:
        self._count += 1
        heapq.heappush(self._due, (self._now + seconds, self._count, action))

    # ---- thao tác
    def _notice(self) -> None:
        for iid in [i for i in self.center.store.incidents if i not in self._seen]:
            self._seen.add(iid)
            self._after(self.pace.review_s, lambda iid=iid: self._review(iid))

    def _review(self, iid: str) -> None:
        inc = self.center.incident(iid)
        if inc.triage is None or inc.triage.decided_by == ActorKind.HUMAN:
            return
        level = inc.triage.category
        if inc.state == S.REVIEW:
            keep = Priority.P1 if level == Priority.CHO_NGUOI_DUYET else level
            decision = ReviewDecision(action="giu_muc", priority=keep, reason=REASON_VI)
            self.center.review(iid, decision, DUTY)
        elif inc.state == S.TRIAGED:
            self.center.set_priority(iid, level, REASON_VI, DUTY)
        self._plan_soon()

    def _plan_soon(self) -> None:
        if not self._planning:
            self._planning = True
            self._after(self.pace.propose_s, self._propose)

    def _propose(self) -> None:
        self._planning = False
        plan = self.center.propose_dispatch(COMMANDER)
        if plan["status"] == "DE_XUAT":
            self._after(self.pace.decide_s, lambda: self._decide(plan["plan_id"]))

    def _decide(self, plan_id: str) -> None:
        orders = self.center.store.plans[plan_id].assignments
        approved = [a.incident_id for a in orders]
        self.center.decide_plan(plan_id, PlanDecision(approve=approved), COMMANDER)
        for iid in approved:
            self._after(self.pace.accept_s, lambda iid=iid: self._accept(iid))

    def _accept(self, iid: str) -> None:
        team = self.center.incident(iid).assigned_team_id
        if team is not None:
            self.center.team_update(team, iid, "nhan", TEAM)
            self._after(self.pace.finish_s, lambda: self._finish(team, iid))

    def _finish(self, team: str, iid: str) -> None:
        self.center.team_update(team, iid, "da_an_toan", TEAM)
        if any(i.state == S.TRIAGED for i in self.center.store.incidents.values()):
            self._plan_soon()  # đội vừa rảnh, còn ca đang chờ


def write_scripted_report(
    center: CommandCenter, scenario: Scenario, path: Path, *, speed: float, limit: int | None = None
) -> int:
    """Diễn tập trọn kịch bản với người thao tác do máy bấm rồi ghi báo cáo (``cuunan-replay --report``)."""
    operator = ScriptedOperator(center)
    try:
        operator.play(scenario, speed=speed, limit=limit)
    finally:
        center.tracing.shutdown()
    report = live_report(center, operator.runner, scenario)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = to_json(report) if path.suffix == ".json" else to_markdown(report)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"Đã ghi báo cáo {path}: {len(report['cases'])} ca, {operator.runner.status.sent} tin.")
    print("\n".join([report["header_vi"], *report["notices_vi"]]))
    failed = [*operator.runner.status.errors, *operator.refused]
    for line in failed:
        print(f"Không thực hiện được: {line}", file=sys.stderr)
    return 1 if failed else 0
