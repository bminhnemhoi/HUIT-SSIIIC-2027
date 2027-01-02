from cuunan.domain.enums import ActorKind, Role, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy.rules.pol_006_report_release import evaluate

FP = "a" * 64
APPROVED = {"approval_id": "ap-1", "fingerprint": FP}
SIGNED = {"report_id": "rp-1", "approval_id": "ap-1", "fingerprint": FP, "approved_report": APPROVED}


def _a(audience, kind=ActorKind.SYSTEM, role=None, **extra):
    """Mặc định là bản xuất của một báo cáo đã duyệt khớp dấu vết (khóa ``approved_report`` do cổng nạp từ kho)."""
    payload = {"audience": audience, "format": "CAP-1.2", **SIGNED, **extra}
    return ProposedAction(
        action="XUAT_BAO_CAO", actor_kind=kind, actor_id="u", actor_role=role, payload=payload
    )


def test_internal_draft_allowed():
    assert evaluate(_a("noi_bo")).verdict == Verdict.CHO_PHEP


def test_external_needs_commander():
    assert evaluate(_a("cap_tren")).verdict == Verdict.HOI_NGUOI
    assert evaluate(_a("cap_tren", ActorKind.HUMAN, Role.CHI_HUY)).verdict == Verdict.CHO_PHEP


def test_edge_operator_cannot_release_externally():
    assert evaluate(_a("cap_tren", ActorKind.HUMAN, Role.TRUC_XA)).verdict == Verdict.HOI_NGUOI


def test_model_cannot_release_externally():
    """F18 T014 (AC-F18-10): mô hình đề nghị gửi ra ngoài là CHAN, kể cả khi tự xưng vai chỉ huy."""
    for audience in ("cap_tren", "ben_ngoai"):
        assert evaluate(_a(audience, ActorKind.MODEL)).verdict == Verdict.CHAN
        assert evaluate(_a(audience, ActorKind.MODEL, Role.CHI_HUY)).verdict == Verdict.CHAN
    assert evaluate(_a("noi_bo", ActorKind.MODEL)).verdict == Verdict.CHO_PHEP  # bản nháp nội bộ vẫn được


# ------------------------------------------------------------------ F17 T013: ra ngoài cần bản đã duyệt khớp dấu vết
CHI_HUY = (ActorKind.HUMAN, Role.CHI_HUY)


def test_external_report_without_approval_asks_human():
    """Chỉ huy xuất ra ngoài một báo cáo chưa duyệt (kho không có bản duyệt): HOI_NGUOI, không phải CHO_PHEP."""
    for fmt in ("CAP-1.2", "sitrep"):
        v = evaluate(_a("cap_tren", *CHI_HUY, format=fmt, approval_id=None, approved_report=None))
        assert v.verdict == Verdict.HOI_NGUOI
        assert "duyệt" in v.reason_vi
    no_report = {"audience": "cap_tren", "format": "CAP-1.2", "approved_report": None}
    bare = ProposedAction(
        action="XUAT_BAO_CAO",
        actor_kind=ActorKind.HUMAN,
        actor_id="u",
        actor_role=Role.CHI_HUY,
        payload=no_report,
    )
    assert evaluate(bare).verdict == Verdict.HOI_NGUOI


def test_external_report_fingerprint_mismatch_asks_human():
    stale = evaluate(_a("cap_tren", *CHI_HUY, fingerprint="b" * 64))
    assert stale.verdict == Verdict.HOI_NGUOI
    assert "dấu vết" in stale.reason_vi.lower()
    other = evaluate(_a("cap_tren", *CHI_HUY, approval_id="ap-2"))
    assert other.verdict == Verdict.HOI_NGUOI


def test_any_non_internal_audience_needs_approval():
    """'Ra ngoài' là mọi audience khác noi_bo, không so bằng một giá trị cụ thể (contracts mục 4)."""
    for audience in ("cap_tren", "ben_ngoai", "bao_chi", "khac"):
        assert evaluate(_a(audience, *CHI_HUY, approved_report=None)).verdict == Verdict.HOI_NGUOI
        assert evaluate(_a(audience, *CHI_HUY)).verdict == Verdict.CHO_PHEP


def test_ledger_export_keeps_commander_rule():
    """Xuất nhật ký quyết định (F02) không phải báo cáo nhanh: không có bản duyệt, vẫn chỉ cần chỉ huy."""
    ledger = {"audience": "ben_ngoai", "format": "jsonl", "report": "nhat_ky_quyet_dinh"}
    action = ProposedAction(
        action="XUAT_BAO_CAO",
        actor_kind=ActorKind.HUMAN,
        actor_id="u",
        actor_role=Role.CHI_HUY,
        payload=ledger,
    )
    assert evaluate(action).verdict == Verdict.CHO_PHEP


def test_gate_loads_approval_from_store(center, commander):
    """Bên gọi tự khai approved_report không có tác dụng: cổng nạp bản duyệt từ kho (FR-016)."""
    lie = ProposedAction(
        action="XUAT_BAO_CAO",
        actor_kind=ActorKind.HUMAN,
        actor_id=commander.actor_id,
        actor_role=Role.CHI_HUY,
        payload={"audience": "cap_tren", "format": "CAP-1.2", **SIGNED},
    )
    decision = center.policy.check(lie)
    assert decision.verdict == Verdict.HOI_NGUOI
    entry = [e for e in center.ledger if e.action == "POLICY:HOI_NGUOI"][-1]
    assert "approved_report" in entry.payload["overridden"]
