"""POL-013: quyền đổi chế độ vận hành theo hướng (F19 T007, AC-F19-07, AC-F19-09).

Bảng quyền lấy từ `specs/019-operating-modes/data-model.md` mục 4 (số luật đã được F18 xác nhận). Luật và loại hành
động `DOI_CHE_DO` chưa có trong mã (F19 T012, T013), nên mọi ca ở đây là xfail strict: khi luật xong chúng XPASS và bộ
kiểm đỏ để nhắc gỡ dấu. Các dòng `drill-script` là GĐ2+ (cần `run_mode` của F35) nên chưa kiểm ở đây.
"""

from __future__ import annotations

import importlib
from typing import Any

import pytest
from pydantic import ValidationError

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import ProposedAction

# `raises` để lỗi trong chính kiểm thử (gõ sai, thiếu import) không bị coi nhầm là "chưa cài": chỉ hai lỗi này là đúng
# lý do (loại hành động chưa có, hoặc tệp luật chưa có).
pending = pytest.mark.xfail(
    strict=True,
    reason="chờ F19 T012, T013: loại hành động DOI_CHE_DO và luật POL-013",
    raises=(ValidationError, ImportError),
)

HA, NANG, GIU = "ha", "nang", "giu"
H, S, M = ActorKind.HUMAN, ActorKind.SYSTEM, ActorKind.MODEL
ALLOW, BLOCK = Verdict.CHO_PHEP, Verdict.CHAN

# (loại tác nhân, mã tác nhân, vai) -> kết quả cho (hạ, nâng, giữ nguyên)
TABLE: list[tuple[ActorKind, str, Role | None, tuple[Verdict, Verdict, Verdict]]] = [
    (H, "cb-truc-01", Role.TRUC_XA, (ALLOW, BLOCK, ALLOW)),
    (H, "cb-chihuy-01", Role.CHI_HUY, (ALLOW, ALLOW, ALLOW)),
    (H, "cb-quantri-01", Role.QUAN_TRI, (ALLOW, ALLOW, ALLOW)),
    (H, "doi-truong-01", Role.DOI_TRUONG, (BLOCK, BLOCK, BLOCK)),
    (H, "khach", None, (BLOCK, BLOCK, BLOCK)),
    (S, "mode-monitor", None, (ALLOW, BLOCK, ALLOW)),
    (S, "he-thong-khac", None, (BLOCK, BLOCK, BLOCK)),
    (M, "mo-hinh", None, (BLOCK, BLOCK, BLOCK)),
]
MODES = {HA: ("ONLINE", "OFFLINE"), NANG: ("OFFLINE", "ONLINE"), GIU: ("OFFLINE", "OFFLINE")}


def _action(kind: ActorKind, actor_id: str, role: Role | None, direction: str, reason: str) -> ProposedAction:
    from_mode, to_mode = MODES[direction]
    payload: dict[str, Any] = {
        "from_mode": from_mode,
        "to_mode": to_mode,
        "direction": direction,
        "reason": reason,
    }
    return ProposedAction(
        action="DOI_CHE_DO", actor_kind=kind, actor_id=actor_id, actor_role=role, payload=payload
    )


def _evaluate(action: ProposedAction):
    return importlib.import_module("cuunan.policy.rules.pol_013_mode_change").evaluate(action)


CASES = [
    pytest.param(kind, actor_id, role, direction, expected[i], id=f"{actor_id}-{direction}")
    for kind, actor_id, role, expected in TABLE
    for i, direction in enumerate((HA, NANG, GIU))
]


@pending
@pytest.mark.parametrize(("kind", "actor_id", "role", "direction", "expected"), CASES)
def test_direction_matrix(kind, actor_id, role, direction, expected):
    result = _evaluate(_action(kind, actor_id, role, direction, "Mạng hội trường đã ổn định"))
    assert result is not None
    assert result.verdict == expected


@pending
@pytest.mark.parametrize(
    "reason",
    ["", "  ", "ab", " a ", " ab "],
    ids=["rong", "khoang-trang", "ngan", "ngan-co-cach", "ngan-sau-khi-bo-cach"],
)
@pytest.mark.parametrize(
    ("kind", "actor_id", "role"), [(H, "cb-chihuy-01", Role.CHI_HUY), (S, "mode-monitor", None)]
)
def test_reason_shorter_than_three_characters_is_blocked_for_everyone(reason, kind, actor_id, role):
    result = _evaluate(_action(kind, actor_id, role, HA, reason))
    assert result is not None
    assert result.verdict == BLOCK


@pending
@pytest.mark.parametrize(
    ("kind", "actor_id", "role"), [(H, "cb-chihuy-01", Role.CHI_HUY), (S, "mode-monitor", None)]
)
def test_reason_of_exactly_three_characters_is_accepted(kind, actor_id, role):
    result = _evaluate(_action(kind, actor_id, role, HA, "abc"))
    assert result is not None
    assert result.verdict == ALLOW


@pending
def test_refusal_is_vietnamese_and_names_who_may_raise():
    result = _evaluate(_action(H, "cb-truc-01", Role.TRUC_XA, NANG, "Mạng hội trường đã ổn định"))
    assert result is not None
    assert "chỉ huy" in result.reason_vi.lower()
    assert "quản trị" in result.reason_vi.lower()


@pending
def test_other_actions_are_not_judged():
    other = ProposedAction(
        action="GIAO_NHIEM_VU",
        actor_kind=H,
        actor_id="cb-chihuy-01",
        actor_role=Role.CHI_HUY,
        payload={"plan_status": "DA_DUYET", "approver_id": "cb-chihuy-01"},
    )
    assert _evaluate(other) is None
