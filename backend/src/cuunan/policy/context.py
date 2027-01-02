"""Bộ nạp ngữ cảnh của cổng chính sách (F18 T036, AC-F18-14, FR-016).

Cổng của ``CommandCenter`` không tin khóa ngữ cảnh do bên gọi tự khai. Trước khi chạy luật, ``StoreContext`` đặt lại các
khóa ở cột "Nạp từ kho" của data-model.md mục 1.1 bằng giá trị đọc từ kho, ghi đè giá trị bên gọi gửi. Không tìm thấy
dữ liệu trong kho thì khóa nhận giá trị "đóng" (``None``, ``False``, ``[]`` hoặc ``"KHONG_CO"``), và luật không bao
giờ cho qua khi thiếu căn cứ (FR-014). Chữ ký của các luật không đổi: luật vẫn chỉ đọc ``action.payload``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

    from cuunan.domain.models import Incident, ProposedAction
    from cuunan.store.memory import MemoryStore

PENDING_PLAN = "DE_XUAT"
NO_PLAN = "KHONG_CO"


class StoreContext:
    """Gọi được như một hàm: nhận hành động, trả bản sao có khóa ngữ cảnh lấy từ kho. Chỉ đọc kho, không ghi."""

    def __init__(self, store: Callable[[], MemoryStore]) -> None:
        self._get_store = store  # hàm trả kho hiện tại: kho có thể được tạo sau cổng

    @property
    def _store(self) -> MemoryStore:
        return self._get_store()

    def __call__(self, action: ProposedAction) -> ProposedAction:
        loaded = self._load(action)
        if not loaded:
            return action
        return action.model_copy(update={"payload": {**action.payload, **loaded}})

    def _incident(self, action: ProposedAction) -> Incident | None:
        return self._store.incidents.get(action.incident_id) if action.incident_id else None

    def _load(self, action: ProposedAction) -> dict[str, Any]:
        inc = self._incident(action)
        p = action.payload
        match action.action:
            case "GUI_TIN_DAN" if p.get("kind") == "diem_danh":
                return self._checkin_round(p.get("round_id"))
            case "GUI_TIN_DAN":
                return {"incident_state": inc.state.value if inc else None}
            case "DOI_MUC_UU_TIEN":
                return {"from": inc.triage.category.value if inc and inc.triage else None}
            case "DAT_TRANG_THAI":
                loaded: dict[str, Any] = {
                    "rule_hits": list(inc.triage.rule_hits) if inc and inc.triage else []
                }
                if p.get("to") == "CONFIRMED":
                    loaded["has_successful_callback"] = bool(inc and inc.has_successful_callback)
                return loaded
            case "GIAO_NHIEM_VU" if p.get("stage") == "de_xuat":
                return {"verified": bool(inc and inc.evidence and inc.triage is not None)}
            case "GIAO_NHIEM_VU":
                return {"plan_status": self._plan_status(action, inc)}
            case "XUAT_BAO_CAO" if p.get("report") != "nhat_ky_quyet_dinh":
                return {"approved_report": self._approved_report(p.get("report_id"))}
            case "GUI_DOI_TAC":
                return self._partner_handoff(action)
            case _:
                return {}

    def _checkin_round(self, round_id: object) -> dict[str, Any]:
        """F32 POL-012: trạng thái và người duyệt của đợt điểm danh trong kho; không có đợt thì mọi khóa ở giá trị đóng."""
        rnd = self._store.checkin_rounds.get(str(round_id)) if round_id else None
        if rnd is None:
            return {"round_state": None, "approver_id": None, "approver_role": None}
        return {
            "round_state": rnd.state,
            "approver_id": rnd.approved_by,
            "approver_role": rnd.approved_role.value if rnd.approved_role else None,
        }

    def _partner_handoff(self, action: ProposedAction) -> dict[str, Any]:
        """F36 POL-019: nội dung thẻ và người duyệt lấy từ thẻ trong kho; không có thẻ của sự vụ đó thì đóng."""
        h = self._store.partner_handoffs.get(str(action.payload.get("handoff_id") or ""))
        if h is None or h.incident_id != action.incident_id:
            return {"body": None, "approver_id": None, "approver_role": None}
        return {
            "body": h.body.model_dump(mode="json"),
            "approver_id": h.approved_by,
            "approver_role": h.approved_role.value if h.approved_role else None,
        }

    def _approved_report(self, report_id: object) -> dict[str, str] | None:
        """F17 T013: mã duyệt và dấu vết của bản đã duyệt trong kho; chưa duyệt hay không có báo cáo thì ``None``."""
        report = self._store.reports.get(str(report_id)) if report_id else None
        if report is None or report.status != "da_duyet" or report.approval is None:
            return None
        return {"approval_id": report.approval.approval_id, "fingerprint": report.fingerprint}

    def _plan_status(self, action: ProposedAction, inc: Incident | None) -> str:
        """data-model.md mục 1.2: ``DA_DUYET`` chỉ khi đủ ba điều kiện lấy từ kho, còn lại là trạng thái thật.

        1. phương án ``plan_id`` có trong kho và đang chờ duyệt;
        2. nếu hành động nhắm một sự vụ: sự vụ nằm trong phương án đó và đang ở ``PROPOSED``;
        3. ``approver_id`` trùng người đang thao tác.
        """
        plan = self._store.plans.get(str(action.payload.get("plan_id") or ""))
        if plan is None:
            return NO_PLAN
        if plan.status != PENDING_PLAN:
            return plan.status
        if action.incident_id is not None:
            in_plan = any(a.incident_id == action.incident_id for a in plan.assignments)
            if not in_plan or inc is None or inc.state.value != "PROPOSED":
                return NO_PLAN
        if action.payload.get("approver_id") != action.actor_id:
            return PENDING_PLAN
        return "DA_DUYET"
