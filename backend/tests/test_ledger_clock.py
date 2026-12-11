"""F02 T022 / F18 T013, phương án (b): mọi bản ghi nhật ký mang giờ của hệ thống, không lấy giờ máy.

Thiết kế (b) đã chốt: ``DecisionLedger`` không giữ đồng hồ; mỗi nơi ghi truyền ``at=`` lấy từ đồng hồ hệ thống
(``CommandCenter.now``, theo ``set_clock`` khi phát lại), và ``PolicyEngine`` nhận ``clock=self.now``. Ghi mà không
truyền ``at`` thì ``DecisionLedger.append`` lấy giờ máy, nên một lời gọi mới quên ``at=`` sẽ lẫn giờ 2026 vào lượt phát
lại 2025 mà không kiểm thử hành vi nào bắt được ngay (chỉ bắt khi đúng đường mã đó chạy trong lượt S1).

Kiểm thử ở đây khóa phần đó bằng cách đọc mã nguồn: mọi lời gọi ``<…ledger>.append(…)`` trong ``src/`` phải có đối số
``at=``. Hành vi đầu–cuối nằm ở ``test_replay.py::test_s1_ledger_times_stay_inside_the_scenario_window`` (mọi bản ghi
của một lượt S1, kể cả ``POLICY:CHAN``, nằm trong khung giờ kịch bản) và ``policy/test_engine.py::
test_logged_verdicts_use_the_engine_clock`` (cổng dùng đồng hồ được truyền vào).
"""

from __future__ import annotations

import ast
from datetime import UTC, datetime
from pathlib import Path

import pytest

from cuunan.domain.enums import Channel, Priority
from cuunan.domain.state_machine import SYSTEM
from cuunan.policy import PolicyViolationError

SRC = Path(__file__).resolve().parents[1] / "src" / "cuunan"


def _receiver(node: ast.expr) -> str:
    """Tên đối tượng nhận lời gọi: ``self.ledger`` → ``ledger``, ``self._ledger`` → ``_ledger``."""
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    return ""


def ledger_appends_without_time(tree: ast.AST) -> list[int]:
    """Số dòng của các lời gọi ``…ledger.append(…)`` không có đối số ``at=``."""
    missing = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "append"
            and "ledger" in _receiver(node.func.value).lower()
            and not any(k.arg == "at" for k in node.keywords)
        ):
            missing.append(node.lineno)
    return missing


def test_detector_itself():
    good = ast.parse("self.ledger.append(entry, at=self.now())\nledger.append(x, at=t)\nitems.append(1)")
    bad = ast.parse("self._ledger.append(entry)\n\nledger.append(x, actor='a')")
    assert ledger_appends_without_time(good) == []
    assert ledger_appends_without_time(bad) == [1, 3]


def test_every_ledger_append_passes_system_time():
    offenders = []
    calls = 0
    for path in sorted(SRC.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        calls += sum(
            1
            for n in ast.walk(tree)
            if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr == "append"
            and "ledger" in _receiver(n.func.value).lower()
        )
        offenders += [f"{path.relative_to(SRC)}:{line}" for line in ledger_appends_without_time(tree)]
    assert calls >= 5, "không tìm thấy lời ghi nhật ký nào: bộ dò đã lệch với mã"
    assert offenders == [], "ghi nhật ký mà không truyền at= (sẽ lấy giờ máy thay vì giờ hệ thống)"


def test_policy_block_uses_scenario_clock_after_set_clock(center):
    """Cổng của CommandCenter đi theo đồng hồ hệ thống cả khi đồng hồ bị thay giữa chừng (phát lại gọi set_clock)."""
    scenario_time = datetime(2025, 11, 19, 21, 30, tzinfo=UTC)
    center.set_clock(lambda: scenario_time)
    r = center.ingest(
        "Cứu với, nước ngập tới mái nhà ở thôn Phú Thứ, xã Tây Hòa, có trẻ sơ sinh", Channel.WEB
    )
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1

    with pytest.raises(PolicyViolationError):
        center.set_priority(r.incident_id, Priority.P3, "hệ thống tự hạ", SYSTEM)
    blocks = [e for e in center.ledger.for_incident(r.incident_id) if e.action == "POLICY:CHAN"]
    assert len(blocks) == 1
    assert blocks[0].at == scenario_time
    times = [e.at for e in center.ledger.for_incident(r.incident_id)]
    assert times == sorted(times)
    assert all(t == scenario_time for t in times)
    assert center.ledger.verify()
