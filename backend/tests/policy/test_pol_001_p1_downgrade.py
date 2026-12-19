import pytest

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy.rules.pol_001_p1_downgrade import evaluate


def _a(kind=ActorKind.HUMAN, role=Role.TRUC_XA, frm="P1", to="P2", reason="đã gọi lại, chỉ cần nhu yếu phẩm"):
    return ProposedAction(
        action="DOI_MUC_UU_TIEN",
        actor_kind=kind,
        actor_id="u",
        actor_role=role,
        incident_id="inc-1",
        payload={"from": frm, "to": to, "reason": reason},
    )


def test_system_cannot_downgrade_p1():
    assert evaluate(_a(kind=ActorKind.SYSTEM, role=None)).verdict == Verdict.CHAN
    assert evaluate(_a(kind=ActorKind.MODEL, role=None)).verdict == Verdict.CHAN


def test_human_with_reason_may_downgrade():
    assert evaluate(_a()).verdict == Verdict.CHO_PHEP


def test_edge_human_without_reason_blocked():
    assert evaluate(_a(reason="  ")).verdict == Verdict.CHAN


def test_not_applicable_to_upgrades_or_other_levels():
    assert evaluate(_a(frm="P2", to="P1", kind=ActorKind.SYSTEM, role=None)) is None
    assert evaluate(_a(frm="P1", to="P1")) is None


# F18 T012 (AC-F18-07): danh sách đóng chỉ gồm cán bộ trực và người chỉ huy. Vai khác, kể cả vai thêm sau vào Role,
# người không có vai, hệ thống và mô hình đều bị chặn với lý do nêu hai vai được phép.
ALLOWED = {Role.TRUC_XA, Role.CHI_HUY}


def test_only_operator_or_commander_may_downgrade():
    from cuunan.ledger import DecisionLedger
    from cuunan.policy import PolicyEngine

    for role in ALLOWED:
        assert evaluate(_a(role=role)).verdict == Verdict.CHO_PHEP
        assert evaluate(_a(role=role, reason=" ")).verdict == Verdict.CHAN  # không lý do: chặn với mọi vai
    outside = [r for r in Role if r not in ALLOWED]
    assert {Role.DOI_TRUONG, Role.QUAN_TRI} <= set(outside)
    for role in [*outside, None]:
        for to in ("P2", "P3"):
            v = evaluate(_a(role=role, to=to))
            assert v.verdict == Verdict.CHAN, role
            assert v.rule_id == "POL-001"
            assert "cán bộ trực" in v.reason_vi
            assert "người chỉ huy" in v.reason_vi
        ledger = DecisionLedger()
        decision = PolicyEngine(ledger).check(_a(role=role, to="P3"))
        assert decision.verdict == Verdict.CHAN
        assert [e.action for e in ledger] == ["POLICY:CHAN"]  # đúng một bản ghi
        assert [r["rule_id"] for r in next(iter(ledger)).payload["rules"]] == ["POL-001"]
    for kind in (ActorKind.SYSTEM, ActorKind.MODEL):
        assert (
            evaluate(_a(kind=kind, role=Role.CHI_HUY)).verdict == Verdict.CHAN
        )  # vai tự khai không cứu được


# AC-F18-07: "hạ P1 không ghi lý do vẫn bị POL-001 trả CHAN với mọi vai". Lý do chỉ gồm ký tự vô hình (dấu cách độ rộng
# 0, nối từ, BOM, ký tự lấp chỗ) không phải khoảng trắng với ``str.strip`` nhưng bị hàm che của nhật ký bỏ đi, nên bản
# ghi đổi mức sẽ có lý do rỗng. Lý do như vậy là không có lý do.
@pytest.mark.parametrize(
    "reason",
    ["​​​", "⁠﻿‌", " ​ ‍ ", "ㅤㅤㅤ", "͏️­"],
    ids=["zwsp", "word-joiner-bom-zwnj", "mixed-spaces", "hangul-filler", "cgj-vs16-shy"],
)
def test_invisible_reason_is_no_reason(reason):
    for role in ALLOWED:
        v = evaluate(_a(role=role, to="P3", reason=reason))
        assert v.verdict == Verdict.CHAN, role
        assert v.reason_vi == "Hạ mức P1 phải ghi lý do"
    assert evaluate(_a(reason="​đã gọi lại, cả nhà an toàn​")).verdict == Verdict.CHO_PHEP
