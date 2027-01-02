"""Lấy đầu vào của báo cáo sau diễn tập từ hệ thống đang chạy. Chỉ đọc: không ghi nhật ký, không đổi sự vụ nào."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from cuunan.drills.ownership import read_rows
from cuunan.drills.report import Drill, build_report
from cuunan.replay.evaluate import dataset_header

if TYPE_CHECKING:
    from cuunan.replay.runner import ReplayRunner
    from cuunan.replay.scenario import Scenario
    from cuunan.service.center import CommandCenter


def last_session(center: CommandCenter) -> str | None:
    """Mã kịch bản của lần phát gần nhất còn trong nhật ký; ``None`` khi chưa phát lần nào."""
    entries = list(center.ledger)
    return next(
        (str(e.payload["scenario_id"]) for e in reversed(entries) if e.action == "REPLAY:BAT_DAU"), None
    )


def live_report(center: CommandCenter, runner: ReplayRunner, scenario: Scenario) -> dict[str, Any]:
    """Báo cáo của buổi gần nhất. Trình phát không còn giữ buổi đó (máy chủ đã khởi động lại) thì chỉ có nhật ký."""
    status = runner.status
    known = status.scenario_id == scenario.scenario_id
    drill = Drill(
        scenario_id=scenario.scenario_id,
        base_time=scenario.base_time,
        schedule=[(m.msg_id, scenario.at(m)) for m in scenario.messages],
        labels=scenario.labels,
        arrivals={ref: a.level for ref, a in runner.arrivals.items()},
        sent=status.sent if known else None,
        max_lag_s=status.max_lag_s if known else None,
        late_count=status.late_count if known else 0,
        label_note_vi=dataset_header(scenario)["warning"],
    )
    return build_report(read_rows(center.ledger), drill)
