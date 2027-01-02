"""Báo cáo tình hình (sitrep) tiếng Việt. SỐ LIỆU LẤY TỪ KHO DỮ LIỆU, KHÔNG DO LLM ĐẾM.

LLM (nếu bật) chỉ được viết lại câu chữ từ bảng số đã tính — bản GĐ0 dùng mẫu tất định.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any, Literal, TypedDict
from zoneinfo import ZoneInfo

from cuunan.domain.enums import IncidentState, Priority
from cuunan.domain.models import DRILL_LINE_VI, Incident, Team
from cuunan.ledger import DecisionLedger, LedgerIntegrityError
from cuunan.reports.template import VULNERABLE_VI, SitrepTemplate, default_template

S = IncidentState
_OPEN = set(IncidentState) - {S.RESOLVED, S.REJECTED}
_VN = ZoneInfo("Asia/Ho_Chi_Minh")


def report_time_vi(iso: str) -> str:
    """Giờ trên báo cáo: "01:30 ngày 20/11/2025 (giờ Việt Nam)". Bảng số giữ giờ dạng ISO cho máy đọc."""
    return f"{datetime.fromisoformat(iso).astimezone(_VN):%H:%M ngày %d/%m/%Y} (giờ Việt Nam)"


def sitrep_numbers(incidents: list[Incident], teams: list[Team], now: datetime) -> dict[str, Any]:
    # Sự vụ đã gộp tay vào sự vụ khác không đếm: tin của nó đã nằm ở sự vụ giữ lại
    incidents = [i for i in incidents if i.merged_into is None]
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


_VUL_VI = VULNERABLE_VI  # nhãn nhóm dễ tổn thương, định nghĩa cùng mẫu báo cáo (reports/template.py)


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


def sitrep_text(
    n: dict[str, Any],
    area: str = "[địa bàn]",
    anchor: Anchor | None = None,
    *,
    mode: str | None = None,
    scenario: str | None = None,
    template: SitrepTemplate | None = None,
    body: str | None = None,
    body_label: str | None = None,
    drill: bool = False,
) -> str:
    """Văn báo cáo nhanh điền từ bảng số theo tệp mô tả mẫu (F17 T024); không truyền thì dùng mẫu tám mục của đội.

    ``mode``: chế độ vận hành (F19); ``scenario``: kịch bản đã nạp dữ liệu, ghi rõ không phải tình hình thật (F04, R9).
    Phần đầu (thời điểm, chế độ, nguồn) và neo nhật ký do hệ thống ghi; mẫu không bỏ được các dòng này.
    ``drill``: số liệu là dữ liệu thử, ghi ``DRILL_LINE_VI`` lên dòng đầu, trước cả tiêu đề của mẫu (FR-016).
    ``body``: phần thân đã viết lại và qua bộ kiểm số (reports/rewrite.py), thay các mục của mẫu; đi kèm ``body_label``.
    """
    tpl = template or default_template()
    lines = [DRILL_LINE_VI] if drill else []
    lines += [tpl.render_title(area), f"Thời điểm: {report_time_vi(n['at'])}"]
    if mode is not None:
        lines.append(f"Chế độ vận hành: {mode}")
    if scenario is not None:  # F04, R9: báo cáo lập trong lúc phát lại không được trông như tình hình thật
        lines.append(f"Nguồn: kịch bản tổng hợp {scenario}, không phải tình hình thật.")
    if body is None:
        lines += ["", *tpl.render_sections(n), "", tpl.footer]
    else:  # F17 T026: phần thân do mô hình viết lại, nhãn ngay sau nó (MODEL_TEXT_LABEL)
        lines += ["", *body.splitlines(), "", body_label or "", tpl.footer]
    if anchor is not None:  # AC-F02-15: neo rời hệ thống cùng bản in; cắt hay viết lại nhật ký sau đó đều lộ
        lines.append(anchor_line_vi(anchor))
    return "\n".join(lines)
