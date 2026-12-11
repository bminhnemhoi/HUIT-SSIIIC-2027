"""Báo cáo tình hình (sitrep) tiếng Việt. SỐ LIỆU LẤY TỪ KHO DỮ LIỆU, KHÔNG DO LLM ĐẾM.

LLM (nếu bật) chỉ được viết lại câu chữ từ bảng số đã tính — bản GĐ0 dùng mẫu tất định.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any, Literal, TypedDict

from cuunan.domain.enums import IncidentState, Priority, Vulnerable
from cuunan.domain.models import Incident, Team
from cuunan.ledger import DecisionLedger, LedgerIntegrityError

S = IncidentState
_OPEN = set(IncidentState) - {S.RESOLVED, S.REJECTED}


def sitrep_numbers(incidents: list[Incident], teams: list[Team], now: datetime) -> dict[str, Any]:
    open_ = [i for i in incidents if i.state in _OPEN]
    prio = Counter(i.triage.category.value for i in open_ if i.triage)
    by_commune = Counter(i.location.commune_name or "Chưa rõ vị trí" for i in open_)
    people_waiting = sum(i.people_count or 0 for i in open_ if i.state not in {S.ASSIGNED, S.EN_ROUTE})
    vul = Counter(v.value for i in open_ for v in i.vulnerable)
    # Đã đề nghị cấp trên hỗ trợ (ESCALATED) vẫn là P1 chưa có đội, giống I4 trong p1_overdue().
    p1_unassigned = [
        i
        for i in open_
        if i.triage and i.triage.category == Priority.P1 and i.state not in {S.ASSIGNED, S.EN_ROUTE}
    ]
    oldest_p1 = max(((now - i.first_reported_at).total_seconds() / 60 for i in p1_unassigned), default=0.0)
    return {
        "at": now.isoformat(),
        "incidents_total": len(incidents),
        "incidents_open": len(open_),
        "resolved": sum(i.state == S.RESOLVED for i in incidents),
        "rejected": sum(i.state == S.REJECTED for i in incidents),
        "reports_total": sum(len(i.report_ids) for i in incidents),
        "by_priority": dict(prio),
        "by_state": dict(Counter(i.state.value for i in incidents)),
        "by_commune": dict(by_commune.most_common()),
        "people_waiting_known": people_waiting,
        "vulnerable": dict(vul),
        "p1_unassigned": len(p1_unassigned),
        # R9 (F17 T005): phần P1 chưa có đội đang chờ cấp trên hỗ trợ; nằm trong p1_unassigned, cùng tập với bàn trực
        "p1_escalated": sum(i.state == S.ESCALATED for i in p1_unassigned),
        "oldest_p1_wait_min": round(oldest_p1),
        "need_location": sum(i.state == S.NEED_INFO for i in incidents),
        "escalated": sum(i.state == S.ESCALATED for i in incidents),
        "teams_total": len(teams),
        "teams_busy": sum(t.status.value == "dang_lam_nhiem_vu" for t in teams),
    }


_VUL_VI = {
    Vulnerable.TRE_SO_SINH.value: "trẻ sơ sinh",
    Vulnerable.TRE_EM.value: "trẻ em",
    Vulnerable.NGUOI_GIA.value: "người già",
    Vulnerable.THAI_PHU.value: "thai phụ",
    Vulnerable.KHUYET_TAT.value: "người khuyết tật",
    Vulnerable.BENH_NEN.value: "người có bệnh nền",
    Vulnerable.NAM_LIET.value: "người nằm liệt",
}


class Anchor(TypedDict):
    """Neo đầu chuỗi (F02 T039, data-model.md mục 6): số thứ tự và băm của bản ghi cuối lúc lập báo cáo."""

    seq: int
    hash: str


AnchorStatus = Literal["ok", "missing", "mismatch"]

_ANCHOR_VI: dict[str, str] = {"missing": "thiếu bản ghi #{seq}", "mismatch": "băm khác"}


def ledger_anchor(ledger: DecisionLedger) -> Anchor | None:
    """Neo của nhật ký hiện tại; nhật ký rỗng thì không có neo."""
    last = ledger.last()
    return None if last is None else {"seq": last.seq, "hash": last.hash}


def check_anchor(ledger: DecisionLedger, anchor: Anchor) -> AnchorStatus:
    """Đối chiếu một neo đã công bố với nhật ký hiện tại (contracts/ledger-canonical-form.md mục 4).

    ``missing``: chuỗi ngắn hơn ``seq + 1`` (bị cắt đuôi). ``mismatch``: bản ghi ở ``seq`` có băm khác (bị viết lại,
    hoặc cắt rồi ghi tiếp), hoặc chuỗi không còn hợp lệ. Chỉ ``ok`` mới là khớp.
    """
    try:
        ledger.verify()
    except LedgerIntegrityError:
        return "mismatch"
    entry = ledger.at(anchor["seq"])
    if entry is None:
        return "missing"
    return "ok" if entry.hash == anchor["hash"].lower() else "mismatch"


def anchor_message_vi(anchor: Anchor, status: AnchorStatus) -> str:
    if status == "ok":
        return "nhật ký khớp neo"
    return f"nhật ký không khớp neo #{anchor['seq']} ({_ANCHOR_VI[status].format(seq=anchor['seq'])})"


def anchor_line_vi(anchor: Anchor) -> str:
    return f"Neo nhật ký: #{anchor['seq']} · {anchor['hash'][:12]}…"


NONE_VI = "chưa có"  # danh sách rỗng (AC-F17-04): ghi rõ, không để câu cụt


def sitrep_text(
    n: dict[str, Any],
    area: str = "[địa bàn]",
    anchor: Anchor | None = None,
    *,
    mode: str | None = None,
    scenario: str | None = None,
) -> str:
    """Văn báo cáo nhanh điền từ bảng số. ``mode``: chế độ vận hành (F19); ``scenario``: tên kịch bản khi đang phát lại."""
    p = n["by_priority"]
    lines = [f"BÁO CÁO NHANH TÌNH HÌNH CỨU NẠN — {area}", f"Thời điểm: {n['at']}"]
    if mode is not None:
        lines.append(f"Chế độ vận hành: {mode}")
    if scenario is not None:  # F04, R9: báo cáo lập trong lúc phát lại không được trông như tình hình thật
        lines.append(f"Nguồn: kịch bản tổng hợp {scenario}, không phải tình hình thật.")
    lines += [
        "",
        f"1. Tiếp nhận: {n['reports_total']} tin, gộp thành {n['incidents_total']} sự vụ; "
        f"đang mở {n['incidents_open']}, đã an toàn {n['resolved']}, đã đóng {n['rejected']}.",
        f"2. Mức ưu tiên (sự vụ đang mở): P1 {p.get('P1', 0)} · P2 {p.get('P2', 0)} · P3 {p.get('P3', 0)}"
        f" · chờ người duyệt {p.get('CHO_NGUOI_DUYET', 0)}.",
        f"3. P1 chưa có đội: {n['p1_unassigned']} (chờ lâu nhất {n['oldest_p1_wait_min']} phút), "
        f"trong đó đã đề nghị cấp trên hỗ trợ: {n.get('p1_escalated', 0)}; "
        f"sự vụ đã đề nghị cấp trên hỗ trợ (mọi mức): {n['escalated']}.",
        f"4. Số người đang chờ cứu (đã biết số): {n['people_waiting_known']}.",
    ]
    vul = ", ".join(
        f"{_VUL_VI.get(k, k)} {v}" for k, v in sorted(n["vulnerable"].items(), key=lambda x: -x[1])
    )
    lines.append(f"5. Sự vụ có nhóm dễ tổn thương: {vul or NONE_VI}.")
    lines.append(f"6. Thiếu vị trí, đang hỏi lại: {n['need_location']}.")
    lines.append(f"7. Lực lượng: {n['teams_busy']}/{n['teams_total']} đội đang làm nhiệm vụ.")
    communes = "; ".join(f"{k} {v}" for k, v in list(n["by_commune"].items())[:10])
    lines.append(f"8. Theo xã/phường: {communes or NONE_VI}.")
    lines += [
        "",
        "Số liệu tính trực tiếp từ hệ thống; bản nháp cần Chỉ huy ký duyệt trước khi gửi (POL-006).",
    ]
    if anchor is not None:  # AC-F02-15: neo rời hệ thống cùng bản in; cắt hay viết lại nhật ký sau đó đều lộ
        lines.append(anchor_line_vi(anchor))
    return "\n".join(lines)
