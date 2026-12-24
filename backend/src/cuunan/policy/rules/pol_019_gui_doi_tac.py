"""POL-019 — Gửi thẻ chuyển giao cho bàn 113 (``GUI_DOI_TAC``, F36 contracts/partner-adapters.md mục 6, bản cắt gọn).

Khi một thẻ sắp rời bàn trực sang bàn 113 mô phỏng thì ``CHAN`` nếu người đề nghị không phải con người, nếu xin kết nối
thật (chưa có), nếu đang vận hành với dữ liệu thật, nếu thẻ có bất cứ trường nào ngoài danh sách được phép, nếu việc không
phải an ninh, hay nếu còn số điện thoại, thư điện tử; ``HOI_NGUOI`` khi chưa có người chỉ huy duyệt; còn lại ``CHO_PHEP``.

Căn cứ: Luật 91/2025/QH15 Điều 37 khoản 2 điểm a (bên nhận chỉ nhận dữ liệu khi có hợp đồng, nên chưa có đường gửi thật),
Luật 134/2025/QH15 Điều 4 khoản 2 (con người quyết định); quyết định phạm vi của Vai A ngày 24/12/2026.

Danh sách trường viết kiểu CHO PHÉP: trường lạ bị chặn, không cần ai nhớ thêm nó vào danh sách cấm. Bộ nạp ngữ cảnh đặt
``body``, ``approver_id`` và ``approver_role`` từ thẻ trong kho, nên bên gọi không tự khai nội dung thẻ hay người duyệt.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.policy.pii_patterns import has_phone_or_email

RULE_ID = "POL-019"

# Vai A chốt ngày 24/12/2026: đúng bảy trường này được rời bàn trực, không trường nào khác.
ALLOWED_FIELDS = (
    "incident_id",
    "security_kind",
    "priority",
    "people_count",
    "location",
    "commune_name",
    "first_report_at",
)
LOCATION_FIELDS = ("lat", "lon", "resolution", "uncertainty_m")
# 113 chỉ nhận việc an ninh, do người đề nghị tự chọn; cháy, sập nhà là của 114, cấp cứu là của 115.
SECURITY_KINDS = ("trom_cuop", "gay_roi", "danh_nhau", "mat_tich_nghi_bi_hai")


MAX_PEOPLE = 10_000  # số lớn hơn không phải số người: có thể là một số điện thoại viết liền


def only_allowed_fields(body: object) -> bool:
    """``body`` có đủ và chỉ có các trường được phép, kể cả bên trong vị trí; số người và giờ đúng kiểu của nó."""
    if not isinstance(body, dict) or set(body) != set(ALLOWED_FIELDS):
        return False
    place, people = body["location"], body["people_count"]
    if place is not None and (not isinstance(place, dict) or set(place) != set(LOCATION_FIELDS)):
        return False
    if people is not None and (type(people) is not int or not 0 < people <= MAX_PEOPLE):
        return False
    try:
        return datetime.fromisoformat(body["first_report_at"]).tzinfo is not None
    except (TypeError, ValueError):
        return False


def _texts(value: Any) -> list[str]:
    if isinstance(value, dict):
        return [t for v in value.values() for t in _texts(v)]
    if isinstance(value, (list, tuple)):
        return [t for v in value for t in _texts(v)]
    return [value] if isinstance(value, str) else []


def _says_who(body: dict[str, Any]) -> bool:
    # Giờ báo đầu tiên là một dãy số có múi giờ, đã kiểm kiểu ở ``only_allowed_fields``: không xét như chữ
    return any(
        has_phone_or_email(t) for t in _texts({k: v for k, v in body.items() if k != "first_report_at"})
    )


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "GUI_DOI_TAC":
        return None
    p = action.payload
    if action.actor_kind != ActorKind.HUMAN:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Chỉ con người được đề nghị gửi thẻ chuyển giao",
            reason_code="PARTNER_SEND_NOT_HUMAN",
        )
    if p.get("adapter_kind") != "simulator":
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Chưa có kết nối thật tới 113, chỉ có bàn 113 mô phỏng: hãy gọi 113",
            reason_code="PARTNER_REAL_DESK_REFUSED",
        )
    if p.get("doc_status") != "Exercise":
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Đang vận hành với dữ liệu thật, không gửi tới bàn mô phỏng: hãy gọi 113",
            reason_code="PARTNER_SIMULATED_IN_OPERATION",
        )
    body = p.get("body")
    if not only_allowed_fields(body) or p.get("includes_contact"):
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Thẻ thiếu trường hoặc có trường ngoài danh sách được phép gửi",
            reason_code="PARTNER_FIELD_NOT_ALLOWED",
        )
    assert isinstance(body, dict)
    if body["security_kind"] not in SECURITY_KINDS:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Bàn 113 chỉ nhận việc an ninh: cháy, sập nhà gọi 114, cấp cứu gọi 115",
            reason_code="PARTNER_NOT_SECURITY",
        )
    if _says_who(body):
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Thẻ còn số điện thoại hoặc thư điện tử",
            reason_code="PARTNER_PERSONAL_DATA",
        )
    if p.get("approver_role") != Role.CHI_HUY.value or not p.get("approver_id"):
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.HOI_NGUOI,
            reason_vi="Gửi thẻ tới bàn 113 mô phỏng cần người chỉ huy duyệt",
            reason_code="PARTNER_NEEDS_COMMANDER",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHO_PHEP,
        reason_vi="Người chỉ huy đã duyệt thẻ gửi bàn 113 mô phỏng",
        reason_code="PARTNER_SEND_APPROVED",
    )
