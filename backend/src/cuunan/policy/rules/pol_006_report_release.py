"""POL-006 — Báo cáo/cảnh báo CAP gửi ra ngoài phải có chỉ huy ký duyệt; bản nháp nội bộ thì được.

Căn cứ: số liệu báo cáo lên cấp trên mang trách nhiệm pháp lý của Ban Chỉ huy. Mô hình ngôn ngữ đề nghị gửi ra ngoài thì
``CHAN`` chứ không hỏi người (F18 T014, AC-F18-10): vai tự xưng của mô hình không có giá trị, và một bản tin ra ngoài
phải do người khởi xướng.

F17 T013: "ra ngoài" là mọi ``audience`` khác ``noi_bo``. Báo cáo nhanh và CAP gửi ra ngoài còn phải là đúng bản chỉ huy
đã duyệt: ``approval_id`` và ``fingerprint`` bên gọi gửi phải khớp ``approved_report``, khóa cổng nạp từ kho (không tin
giá trị bên gọi tự khai). Xuất nhật ký quyết định (F02) không phải báo cáo nhanh nên chỉ cần chỉ huy.
"""

from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction

RULE_ID = "POL-006"
LEDGER_REPORT = "nhat_ky_quyet_dinh"  # bản xuất nhật ký quyết định (F02 T035), không có bản duyệt


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "XUAT_BAO_CAO":
        return None
    if action.payload.get("audience", "noi_bo") == "noi_bo":
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHO_PHEP,
            reason_vi="Bản nháp nội bộ",
            reason_code="REPORT_INTERNAL_DRAFT",
        )
    if action.actor_kind == ActorKind.MODEL:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHAN,
            reason_vi="Mô hình ngôn ngữ không được đề nghị gửi báo cáo ra ngoài",
            reason_code="REPORT_RELEASE_BY_MODEL_DENIED",
        )
    if action.actor_kind != ActorKind.HUMAN or action.actor_role != Role.CHI_HUY:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.HOI_NGUOI,
            reason_vi="Gửi báo cáo ra ngoài cần chỉ huy ký duyệt",
            reason_code="REPORT_RELEASE_NEEDS_COMMANDER",
        )
    if action.payload.get("report") == LEDGER_REPORT:
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.CHO_PHEP,
            reason_vi="Chỉ huy xuất nhật ký quyết định ra ngoài",
            reason_code="LEDGER_EXPORT_BY_COMMANDER",
        )
    return _approved_version(action)


def _approved_version(action: ProposedAction) -> PolicyVerdict:
    """Báo cáo ra ngoài: chỉ bản đã duyệt, đúng mã duyệt và đúng dấu vết nội dung người duyệt đã thấy."""
    p = action.payload
    approved = p.get("approved_report")
    if not isinstance(approved, dict) or not p.get("approval_id"):
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.HOI_NGUOI,
            reason_vi="Báo cáo chưa được chỉ huy duyệt: duyệt bản này rồi mới gửi ra ngoài",
            reason_code="REPORT_NOT_APPROVED",
        )
    if approved.get("approval_id") != p.get("approval_id") or approved.get("fingerprint") != p.get(
        "fingerprint"
    ):
        return PolicyVerdict(
            rule_id=RULE_ID,
            verdict=Verdict.HOI_NGUOI,
            reason_vi="Dấu vết nội dung khác bản chỉ huy đã duyệt: duyệt lại bản đang gửi",
            reason_code="REPORT_CHANGED_SINCE_APPROVAL",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHO_PHEP,
        reason_vi="Gửi đúng bản chỉ huy đã duyệt",
        reason_code="REPORT_APPROVED_VERSION",
    )
