"""Báo cáo tình hình (sitrep) tiếng Việt. SỐ LIỆU LẤY TỪ KHO DỮ LIỆU, KHÔNG DO LLM ĐẾM.

LLM (nếu bật) chỉ được viết lại câu chữ từ bảng số đã tính — bản GĐ0 dùng mẫu tất định.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any

from cuunan.domain.enums import IncidentState, Priority, Vulnerable
from cuunan.domain.models import Incident, Team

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


def sitrep_text(n: dict[str, Any], area: str = "[địa bàn]") -> str:
    p = n["by_priority"]
    lines = [
        f"BÁO CÁO NHANH TÌNH HÌNH CỨU NẠN — {area}",
        f"Thời điểm: {n['at']}",
        "",
        f"1. Tiếp nhận: {n['reports_total']} tin, gộp thành {n['incidents_total']} sự vụ; "
        f"đang mở {n['incidents_open']}, đã an toàn {n['resolved']}, đã đóng {n['rejected']}.",
        f"2. Mức ưu tiên (sự vụ đang mở): P1 {p.get('P1', 0)} · P2 {p.get('P2', 0)} · P3 {p.get('P3', 0)}"
        f" · chờ người duyệt {p.get('CHO_NGUOI_DUYET', 0)}.",
        f"3. P1 chưa có đội: {n['p1_unassigned']} (chờ lâu nhất {n['oldest_p1_wait_min']} phút); "
        f"đã đề nghị cấp trên hỗ trợ: {n['escalated']}.",
        f"4. Số người đang chờ cứu (đã biết số): {n['people_waiting_known']}.",
    ]
    if n["vulnerable"]:
        vul = ", ".join(
            f"{_VUL_VI.get(k, k)} {v}" for k, v in sorted(n["vulnerable"].items(), key=lambda x: -x[1])
        )
        lines.append(f"5. Sự vụ có nhóm dễ tổn thương: {vul}.")
    lines.append(f"6. Thiếu vị trí, đang hỏi lại: {n['need_location']}.")
    lines.append(f"7. Lực lượng: {n['teams_busy']}/{n['teams_total']} đội đang làm nhiệm vụ.")
    lines.append(
        "8. Theo xã/phường: " + "; ".join(f"{k} {v}" for k, v in list(n["by_commune"].items())[:10]) + "."
    )
    lines += [
        "",
        "Số liệu tính trực tiếp từ hệ thống; bản nháp cần Chỉ huy ký duyệt trước khi gửi (POL-006).",
    ]
    return "\n".join(lines)
