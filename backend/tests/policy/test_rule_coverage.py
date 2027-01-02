"""F18 T008 (AC-F18-02): bảng ca mẫu cho từng luật trong ``RULES``.

Mỗi luật có ít nhất một ca ``CHO_PHEP`` và một ca ``CHAN``; luật nào có nhánh ``HOI_NGUOI`` thì có thêm ca đó. Luật mới
được đăng ký mà chưa có ca mẫu, hay loại hành động mới mà không luật nào áp dụng, đều làm kiểm thử đỏ, để không luật
nào vào bộ luật mà thiếu ca chứng minh nó chặn được.
"""

from __future__ import annotations

import ast
import inspect
import re
import sys
import types
import typing

import pytest

from cuunan.comms.templates import FOOTER
from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy import engine
from cuunan.policy.engine import RULES

ALLOW, ASK, BLOCK = Verdict.CHO_PHEP, Verdict.HOI_NGUOI, Verdict.CHAN
SYS = {"actor_kind": ActorKind.SYSTEM, "actor_id": "he-thong"}
MODEL = {"actor_kind": ActorKind.MODEL, "actor_id": "llm"}


def _human(role: Role | None) -> dict:
    return {"actor_kind": ActorKind.HUMAN, "actor_id": f"nguoi-{role or 'khong-vai'}", "actor_role": role}


TRUC, CHI_HUY, DOI, QUAN_TRI = (
    _human(r) for r in (Role.TRUC_XA, Role.CHI_HUY, Role.DOI_TRUONG, Role.QUAN_TRI)
)


def _a(action: str, who: dict, incident_id: str | None = "inc-1", **payload) -> ProposedAction:
    return ProposedAction(action=action, incident_id=incident_id, payload=payload, **who)


# F36: thân thẻ gửi bàn 113 mô phỏng, đúng bảy trường được phép
CARD_BODY = {
    "incident_id": "inc-1",
    "security_kind": "trom_cuop",
    "priority": "P2",
    "people_count": 3,
    "location": {"lat": 12.9, "lon": 109.1, "resolution": "THON_TO", "uncertainty_m": 142.0},
    "commune_name": "Xã Hòa Thịnh",
    "first_report_at": "2025-11-19T08:00:00+07:00",
}


# (mã luật) -> danh sách (mô tả, hành động, kết luận mong đợi của luật đó)
CASES: dict[str, list[tuple[str, ProposedAction, Verdict]]] = {
    "POL-001": [
        (
            "trực xã hạ P1 có lý do",
            _a("DOI_MUC_UU_TIEN", TRUC, **{"from": "P1", "to": "P2", "reason": "đã gọi lại"}),
            ALLOW,
        ),
        (
            "hệ thống hạ P1",
            _a("DOI_MUC_UU_TIEN", SYS, **{"from": "P1", "to": "P2", "reason": "điểm thấp"}),
            BLOCK,
        ),
        ("đội trưởng hạ P1", _a("DOI_MUC_UU_TIEN", DOI, **{"from": "P1", "to": "P3", "reason": "x"}), BLOCK),
    ],
    "POL-002": [
        (
            "mẫu đã duyệt có dòng tự động",
            _a("GUI_TIN_DAN", SYS, template_id="TIEP_NHAN", body_vi=f"Đã nhận. {FOOTER}"),
            ALLOW,
        ),
        (
            "thiếu dòng tin tự động",
            _a("GUI_TIN_DAN", SYS, template_id="TIEP_NHAN", body_vi="Đã nhận."),
            BLOCK,
        ),
        ("tin ngoài mẫu", _a("GUI_TIN_DAN", SYS, template_id="TU_SOAN", body_vi=f"x {FOOTER}"), ASK),
    ],
    "POL-003": [
        ("đã che", _a("GOI_LLM_DAM_MAY", SYS, None, text="Nhà bà [SĐT] ở thôn Mỹ Xuân"), ALLOW),
        ("còn số điện thoại", _a("GOI_LLM_DAM_MAY", SYS, None, text="gọi 0900000123"), BLOCK),
        ("còn tên người", _a("GOI_LLM_DAM_MAY", SYS, None, text="Nhà bà Lan ở thôn Mỹ Xuân"), BLOCK),
    ],
    "POL-004": [
        (
            "chỉ huy, phương án đã duyệt",
            _a("GIAO_NHIEM_VU", CHI_HUY, plan_status="DA_DUYET", approver_id="chi-huy"),
            ALLOW,
        ),
        ("thiếu người duyệt", _a("GIAO_NHIEM_VU", CHI_HUY, plan_status="DA_DUYET", approver_id=""), BLOCK),
        ("hệ thống tự giao", _a("GIAO_NHIEM_VU", SYS, plan_status="DA_DUYET", approver_id="chi-huy"), BLOCK),
    ],
    "POL-005": [
        (
            "trực xã bác bỏ có lý do",
            _a("DAT_TRANG_THAI", TRUC, to="REJECTED", rule_hits=[], reason="tin trùng"),
            ALLOW,
        ),
        (
            "hệ thống bác bỏ ca tính mạng",
            _a("DAT_TRANG_THAI", SYS, to="REJECTED", rule_hits=["R_TINH_MANG_MAC_KET"]),
            BLOCK,
        ),
        ("quản trị bác bỏ", _a("DAT_TRANG_THAI", QUAN_TRI, to="REJECTED", rule_hits=[], reason="x"), BLOCK),
    ],
    "POL-006": [
        ("bản nháp nội bộ", _a("XUAT_BAO_CAO", SYS, None, audience="noi_bo"), ALLOW),
        (
            "chỉ huy gửi ra ngoài bản đã duyệt",
            _a(
                "XUAT_BAO_CAO",
                CHI_HUY,
                None,
                audience="cap_tren",
                approval_id="ap-1",
                fingerprint="a" * 64,
                approved_report={"approval_id": "ap-1", "fingerprint": "a" * 64},
            ),
            ALLOW,
        ),
        (
            "chỉ huy gửi ra ngoài bản chưa duyệt (F17 T013)",
            _a("XUAT_BAO_CAO", CHI_HUY, None, audience="cap_tren"),
            ASK,
        ),
        ("trực xã xin gửi ra ngoài", _a("XUAT_BAO_CAO", TRUC, None, audience="cap_tren"), ASK),
        (
            "mô hình đề nghị gửi ra ngoài",
            _a("XUAT_BAO_CAO", {**MODEL, "actor_role": Role.CHI_HUY}, None, audience="ben_ngoai"),
            BLOCK,
        ),
    ],
    "POL-007": [
        (
            "gợi ý địa danh ở ONLINE",
            _a(
                "GOI_DICH_VU_BAN_DO", SYS, None, kind="suggest", mode="ONLINE", query="thôn Mỹ Xuân Hòa Thịnh"
            ),
            ALLOW,
        ),
        (
            "truy vấn còn SĐT",
            _a("GOI_DICH_VU_BAN_DO", SYS, None, kind="suggest", mode="ONLINE", query="0900000123 Hòa Thịnh"),
            BLOCK,
        ),
        (
            "chế độ OFFLINE",
            _a("GOI_DICH_VU_BAN_DO", SYS, None, kind="suggest", mode="OFFLINE", query="Hòa Thịnh"),
            BLOCK,
        ),
        (
            "ma trận mang tọa độ khi cấu hình chưa cho phép",
            _a(
                "GOI_DICH_VU_BAN_DO",
                SYS,
                None,
                kind="matrix",
                mode="ONLINE",
                query="ma trận 3×4 car",
                has_coords=True,
            ),
            BLOCK,
        ),
    ],
    "POL-008": [
        (
            "đã có gọi lại xác nhận",
            _a("DAT_TRANG_THAI", TRUC, to="CONFIRMED", has_successful_callback=True),
            ALLOW,
        ),
        ("chưa có gọi lại", _a("DAT_TRANG_THAI", SYS, to="CONFIRMED", has_successful_callback=False), BLOCK),
    ],
    "POL-009": [
        (
            "đội đã lên đường",
            _a(
                "GUI_TIN_DAN",
                SYS,
                template_id="DOI_DANG_DEN",
                body_vi=f"x {FOOTER}",
                slots=["ticket", "eta"],
                incident_state="EN_ROUTE",
            ),
            ALLOW,
        ),
        (
            "hứa giờ đến lúc mới giao đội",
            _a(
                "GUI_TIN_DAN",
                SYS,
                template_id="DOI_DANG_DEN",
                body_vi=f"x {FOOTER}",
                slots=["ticket", "eta"],
                incident_state="ASSIGNED",
            ),
            BLOCK,
        ),
    ],
    "POL-010": [
        ("đã qua kiểm chứng", _a("GIAO_NHIEM_VU", SYS, stage="de_xuat", verified=True), ALLOW),
        ("chưa có sổ bằng chứng", _a("GIAO_NHIEM_VU", SYS, stage="de_xuat", verified=False), BLOCK),
    ],
    "POL-011": [
        (
            "chỉ huy, dữ liệu diễn tập",
            _a("LAM_MOI_DU_LIEU_DEMO", CHI_HUY, None, data_status="Exercise"),
            ALLOW,
        ),
        ("dữ liệu thật", _a("LAM_MOI_DU_LIEU_DEMO", CHI_HUY, None, data_status="Actual"), BLOCK),
        ("trực xã xin làm mới", _a("LAM_MOI_DU_LIEU_DEMO", TRUC, None, data_status="Exercise"), ASK),
    ],
    "POL-012": [
        (
            "đợt đã duyệt bởi chỉ huy",
            _a(
                "GUI_TIN_DAN",
                SYS,
                None,
                kind="diem_danh",
                round_id="DDABCDEF",
                approver_id="chi-huy-a",
                approver_role="chi_huy",
                round_state="da_duyet",
            ),
            ALLOW,
        ),
        (
            "người duyệt là trực xã",
            _a(
                "GUI_TIN_DAN",
                SYS,
                None,
                kind="diem_danh",
                round_id="DDABCDEF",
                approver_id="truc-b",
                approver_role="truc_xa",
                round_state="da_duyet",
            ),
            BLOCK,
        ),
        (
            "đợt còn là nháp",
            _a(
                "GUI_TIN_DAN",
                SYS,
                None,
                kind="diem_danh",
                round_id="DDABCDEF",
                approver_id="chi-huy-a",
                approver_role="chi_huy",
                round_state="nhap",
            ),
            BLOCK,
        ),
    ],
    "POL-013": [
        (
            "trực xã hạ chế độ",
            _a(
                "DOI_CHE_DO",
                TRUC,
                None,
                from_mode="ONLINE",
                to_mode="OFFLINE",
                direction="ha",
                reason="mất mạng",
            ),
            ALLOW,
        ),
        (
            "trực xã nâng chế độ",
            _a(
                "DOI_CHE_DO",
                TRUC,
                None,
                from_mode="OFFLINE",
                to_mode="ONLINE",
                direction="nang",
                reason="có mạng lại",
            ),
            BLOCK,
        ),
        (
            "mô hình đổi chế độ",
            _a(
                "DOI_CHE_DO",
                MODEL,
                None,
                from_mode="ONLINE",
                to_mode="OFFLINE",
                direction="ha",
                reason="mất mạng",
            ),
            BLOCK,
        ),
    ],
    "POL-019": [
        (
            "người chỉ huy đã duyệt thẻ gửi bàn mô phỏng",
            _a(
                "GUI_DOI_TAC",
                CHI_HUY,
                handoff_id="hf-1",
                adapter_kind="simulator",
                doc_status="Exercise",
                body=CARD_BODY,
                approver_id="chi-huy-a",
                approver_role="chi_huy",
            ),
            ALLOW,
        ),
        (
            "cán bộ trực đề xuất, chưa ai duyệt",
            _a(
                "GUI_DOI_TAC",
                TRUC,
                handoff_id="hf-1",
                adapter_kind="simulator",
                doc_status="Exercise",
                body=CARD_BODY,
            ),
            ASK,
        ),
        (
            "thẻ có trường ngoài danh sách",
            _a(
                "GUI_DOI_TAC",
                CHI_HUY,
                handoff_id="hf-1",
                adapter_kind="simulator",
                doc_status="Exercise",
                body=CARD_BODY | {"ticket_code": "MA-THU"},
                approver_id="chi-huy-a",
                approver_role="chi_huy",
            ),
            BLOCK,
        ),
    ],
    "POL-024": [
        ("chỉ huy bật lại có lý do", _a("BAT_LAI_TU_DONG_HOA", CHI_HUY, None, reason="đã rà soát"), ALLOW),
        ("trực xã bật lại", _a("BAT_LAI_TU_DONG_HOA", TRUC, None, reason="đã rà soát"), BLOCK),
    ],
}


def _rule_ids() -> dict[str, types.ModuleType]:
    found = {}
    for rule in RULES:
        module = sys.modules[rule.__module__]
        found[module.RULE_ID] = module
    return found


def test_every_registered_rule_has_a_case_table():
    assert sorted(_rule_ids()) == sorted(CASES)


@pytest.mark.parametrize("rule_id", sorted(CASES))
def test_every_rule_has_allow_and_block_case(rule_id):
    module = _rule_ids().get(rule_id)
    assert module is not None, f"{rule_id} có ca mẫu nhưng chưa đăng ký trong RULES"
    seen = set()
    for label, action, expected in CASES[rule_id]:
        verdict = module.evaluate(action)  # type: ignore[attr-defined]
        assert verdict is not None, f"{rule_id}: ca '{label}' không thuộc phạm vi luật"
        assert (verdict.rule_id, verdict.verdict) == (rule_id, expected), label
        assert verdict.reason_vi.strip()
        seen.add(verdict.verdict)
    needed = {ALLOW, BLOCK} | ({ASK} if "Verdict.HOI_NGUOI" in inspect.getsource(module) else set())
    assert needed <= seen, f"{rule_id} thiếu ca {sorted(needed - seen)}"


def test_every_action_type_has_a_rule():
    action_types = set(typing.get_args(ProposedAction.model_fields["action"].annotation))
    covered = {action.action for cases in CASES.values() for _, action, _ in cases}
    assert action_types <= covered, f"loại hành động chưa có luật: {sorted(action_types - covered)}"


# F18 T060 (data-model mục 2): mã lý do để giao diện dịch lý do theo ngôn ngữ (F43); ``reason_vi`` giữ nguyên.
REASON_CODE = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")


def reason_codes_in_source(module: types.ModuleType) -> set[str]:
    """Mã lý do viết trong mô-đun luật, đọc từ cây cú pháp nên thấy cả nhánh chưa có ca mẫu.

    Mọi lời gọi ``PolicyVerdict`` phải truyền ``reason_code``. Giá trị là chuỗi cố định, hoặc ``reason_code=reason_code``
    trong hàm phụ có tham số ``reason_code`` chỉ nhận theo tên (để nơi gọi hàm phụ cũng phải viết chuỗi cố định).
    """
    tree = ast.parse(inspect.getsource(module))
    codes: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            positional = [a.arg for a in (*node.args.posonlyargs, *node.args.args)]
            assert "reason_code" not in positional, (
                f"{module.RULE_ID}: {node.name} phải nhận reason_code theo tên"
            )
        if not isinstance(node, ast.Call):
            continue
        kw = {k.arg: k.value for k in node.keywords}
        if isinstance(node.func, ast.Name) and node.func.id == "PolicyVerdict":
            assert "reason_code" in kw, (
                f"{module.RULE_ID} dòng {node.lineno}: PolicyVerdict thiếu reason_code"
            )
        value = kw.get("reason_code")
        if value is None:
            continue
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            codes.add(value.value)
        else:
            where = f"{module.RULE_ID} dòng {node.lineno}: reason_code phải là chuỗi cố định"
            assert isinstance(value, ast.Name), where
            assert value.id == "reason_code", where
    return codes


def test_every_verdict_has_a_reason_code():
    """Mọi kết luận của mọi luật trong RULES mang ``reason_code`` đúng dạng; mỗi mã thuộc đúng một luật; mã của cổng
    (luật lỗi, không nạp được ngữ cảnh) không trùng mã của luật nào."""
    owner: dict[str, str] = {}
    for rule_id, module in _rule_ids().items():
        written = reason_codes_in_source(module)
        assert written, f"{rule_id} chưa có mã lý do"
        for label, action, _ in CASES[rule_id]:
            verdict = module.evaluate(action)  # type: ignore[attr-defined]
            assert getattr(verdict, "reason_code", None) in written, (rule_id, label)
        for code in sorted(written):
            assert REASON_CODE.match(code), (rule_id, code)
            assert owner.setdefault(code, rule_id) == rule_id, (
                f"mã {code} thuộc cả {owner[code]} và {rule_id}"
            )
    for name in ("CRASH_REASON_CODE", "CONTEXT_REASON_CODE"):
        code = getattr(engine, name, None)
        assert isinstance(code, str), name
        assert REASON_CODE.match(code), name
        assert code not in owner, f"mã {code} của cổng trùng mã của {owner.get(code)}"
