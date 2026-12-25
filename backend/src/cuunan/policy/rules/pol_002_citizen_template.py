"""POL-002 — Tin gửi người dân phải dùng mẫu đã duyệt; ngoài mẫu thì phải hỏi người.

Căn cứ: tránh tin sai lệch gây hoảng loạn; Luật AI 134/2025 về minh bạch nội dung do AI tạo.

Tin điểm danh (F32, ``kind = "diem_danh"``) dùng kho mẫu hai dạng: mẫu chưa có người duyệt, hay khác phiên bản đã duyệt,
thì phải hỏi người (AC-F32-10); thiếu dòng tin tự động ở bản đầy đủ hay bản SMS thì chặn.
"""

from cuunan.comms.templates import CATALOGUE, CHECKIN_SMS_FOOTER, CHECKIN_TEMPLATES, FOOTER
from cuunan.domain.enums import Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction

RULE_ID = "POL-002"


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "GUI_TIN_DAN":
        return None
    tpl = action.payload.get("template_id")
    body = str(action.payload.get("body_vi", ""))
    if action.payload.get("kind") == "diem_danh":
        return _checkin(action)
    template = CATALOGUE.get(str(tpl))
    if template is None:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.HOI_NGUOI,
            reason_vi="Tin ngoài mẫu đã duyệt: cần người duyệt trước khi gửi",
            reason_code="CITIZEN_MSG_OFF_TEMPLATE",
        )
    version = action.payload.get("template_version", template.version)
    if not template.approved or version != template.version:
        # F16 US7 (AC-F16-23): mẫu chưa ghi người duyệt, hoặc tin mang bản câu chữ khác bản đã duyệt
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.HOI_NGUOI,
            reason_vi=f"Mẫu {template.id} bản {version} chưa có người duyệt: cần người duyệt trước khi gửi",
            reason_code="CITIZEN_TEMPLATE_UNAPPROVED",
        )
    if FOOTER not in body:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Thiếu dòng ghi rõ đây là tin tự động",
            reason_code="CITIZEN_MSG_FOOTER_MISSING",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHO_PHEP,
        reason_vi=f"Mẫu {template.id} bản {template.version} đã duyệt",
        reason_code="CITIZEN_TEMPLATE_APPROVED",
    )


def _checkin(action: ProposedAction) -> PolicyVerdict:
    p = action.payload
    tpl = CHECKIN_TEMPLATES.get(str(p.get("template_id")))
    if tpl is None or tpl.approved_by is None or tpl.version != p.get("template_version"):
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.HOI_NGUOI,
            reason_vi="Mẫu tin chưa được duyệt: cần người có thẩm quyền duyệt câu chữ trước khi gửi",
            reason_code="CHECKIN_TEMPLATE_UNAPPROVED",
        )
    if FOOTER not in str(p.get("body_vi", "")) or CHECKIN_SMS_FOOTER not in str(p.get("sms", "")):
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Thiếu dòng ghi rõ đây là tin tự động",
            reason_code="CITIZEN_MSG_FOOTER_MISSING",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHO_PHEP,
        reason_vi=f"Mẫu {tpl.template_id} bản {tpl.version} đã duyệt",
        reason_code="CHECKIN_TEMPLATE_APPROVED",
    )
