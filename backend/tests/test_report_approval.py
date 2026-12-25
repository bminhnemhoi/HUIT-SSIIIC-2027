"""F17 T008 (AC-F17-03, AC-F17-05 đến AC-F17-08; contracts/report-api.md mục 1–4): duyệt và xuất báo cáo.

Bản nháp là ảnh chụp bảng số, văn, neo nhật ký và bản CAP lúc tạo, xác định bằng dấu vết nội dung. Người chỉ huy duyệt
đúng một bản bằng dấu vết mình đang thấy; xuất ra ngoài chỉ được với bản đã duyệt và trả đúng nội dung đã duyệt.
"""

from __future__ import annotations

import json
import threading

import pytest

from cuunan.auth.permissions import RoleDeniedError
from cuunan.domain.enums import ActorKind, Channel, Role
from cuunan.domain.state_machine import Actor
from cuunan.policy.engine import PolicyViolationError
from tests.intake_helpers import submit
from tests.test_center_flow import MSG_A, MSG_B


def _actions(center) -> list[str]:
    return [e.action for e in center.ledger]


@pytest.fixture
def draft(center, operator):
    center.ingest(MSG_A, Channel.ZALO)
    return center.create_report(operator)


def test_draft_is_a_snapshot(center, operator, draft):
    assert draft.status == "nhap"
    assert draft.created_by == operator.actor_id
    assert draft.numbers.incidents_total == len(center.store.incidents)
    assert draft.ledger_anchor is not None
    assert draft.anchor_taken_at is not None
    assert draft.mode == center.settings.mode.value
    assert draft.text_source == "mau"
    assert center.get_report(draft.report_id) == draft
    entry = next(e for e in center.ledger if e.action == "REPORT:NHAP")
    assert entry.payload["report_id"] == draft.report_id
    assert entry.payload["fingerprint"] == draft.fingerprint
    assert entry.payload["ledger_anchor"] == draft.ledger_anchor.model_dump()
    # data-model mục 5: nhật ký chỉ mang mã và dấu vết, không mang văn báo cáo hay tệp CAP
    assert "BÁO CÁO" not in json.dumps(entry.payload, ensure_ascii=False)


def test_draft_needs_a_desk_role(center):
    team_lead = Actor(ActorKind.HUMAN, "doi-c", Role.DOI_TRUONG)
    with pytest.raises(RoleDeniedError):
        center.create_report(team_lead)
    assert _actions(center)[-1] == "AUTH:TU_CHOI"
    assert not center.store.reports


def test_external_export_needs_approved_version(center, commander, draft):
    for fmt in ("sitrep", "cap"):
        with pytest.raises(PolicyViolationError) as err:
            center.export_report(draft.report_id, fmt, "cap_tren", commander)
        assert err.value.decision.verdict.value == "HOI_NGUOI"
        assert "POL-006" in err.value.decision.rule_ids
        assert _actions(center)[-1] == "POLICY:HOI_NGUOI"
    assert "REPORT:SITREP" not in _actions(center)
    assert "REPORT:XUAT_CAP" not in _actions(center)
    # Nội bộ thì được, cùng nội dung, tên tệp ghi rõ là nháp nội bộ
    media, body, filename = center.export_report(draft.report_id, "sitrep", "noi_bo", commander)
    assert media.startswith("text/plain")
    assert body == draft.text_vi
    assert "nhap-noi-bo" in filename
    approval = center.approve_report(draft.report_id, draft.fingerprint, commander)
    media, body, filename = center.export_report(draft.report_id, "sitrep", "cap_tren", commander)
    assert body == draft.text_vi
    assert "nhap" not in filename
    entry = [e for e in center.ledger if e.action == "REPORT:SITREP"][-1]
    assert entry.payload["report_id"] == draft.report_id
    assert entry.payload["approval_id"] == approval.approval_id
    assert entry.payload["audience"] == "cap_tren"
    media, body, _ = center.export_report(draft.report_id, "cap", "cap_tren", commander)
    assert media == "application/xml"
    assert body == draft.cap.xml
    cap_entry = [e for e in center.ledger if e.action == "REPORT:XUAT_CAP"][-1]
    assert cap_entry.payload["report_id"] == draft.report_id
    assert cap_entry.payload["approval_id"] == approval.approval_id
    assert cap_entry.payload["msg_type"] == draft.cap.msg_type
    assert cap_entry.payload["identifier"] == draft.cap.identifier


def test_operator_cannot_approve(center, operator, draft):
    with pytest.raises(RoleDeniedError):
        center.approve_report(draft.report_id, draft.fingerprint, operator)
    assert _actions(center)[-1] == "AUTH:TU_CHOI"
    assert center.get_report(draft.report_id).status == "nhap"
    assert "REPORT:DUYET" not in _actions(center)


def test_changed_numbers_need_reapproval(center, operator, commander, draft):
    center.approve_report(draft.report_id, draft.fingerprint, commander)
    center.ingest(MSG_B, Channel.SMS)
    center.ingest(
        "Cứu với, nhà tôi ở thôn Phú Thứ xã Hòa Thịnh, nước ngập tới cổ, có 3 người già", Channel.SMS
    )
    newer = center.create_report(operator)
    assert newer.fingerprint != draft.fingerprint
    with pytest.raises(PolicyViolationError):
        center.export_report(newer.report_id, "cap", "cap_tren", commander)
    # Bản cũ đã duyệt vẫn xuất được, đúng nội dung cũ chứ không lấy số liệu mới
    assert center.export_report(draft.report_id, "cap", "cap_tren", commander)[1] == draft.cap.xml
    assert center.export_report(draft.report_id, "sitrep", "cap_tren", commander)[1] == draft.text_vi


def test_approval_needs_the_fingerprint_on_screen(center, commander, draft):
    from cuunan.service.center import ReportConflictError

    with pytest.raises(ReportConflictError, match=r"Nội dung đã khác bản bạn đang xem. Tải lại rồi duyệt."):
        center.approve_report(draft.report_id, "b" * 64, commander)
    assert center.get_report(draft.report_id).status == "nhap"
    assert "REPORT:DUYET" not in _actions(center)


def test_one_ledger_entry_per_approval(center, commander, draft):
    approval = center.approve_report(draft.report_id, draft.fingerprint, commander)
    assert approval.fingerprint == draft.fingerprint
    assert approval.approver_id == commander.actor_id
    entries = [e for e in center.ledger if e.action == "REPORT:DUYET"]
    assert len(entries) == 1
    assert entries[0].payload["report_id"] == draft.report_id
    assert entries[0].payload["approval_id"] == approval.approval_id
    assert entries[0].payload["fingerprint"] == draft.fingerprint
    approved = center.get_report(draft.report_id)
    assert approved.status == "da_duyet"
    assert approved.approval == approval
    assert approved.fingerprint == draft.fingerprint


def test_double_approve_one_effective(center, draft):
    from cuunan.service.center import ReportConflictError

    a = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)
    b = Actor(ActorKind.HUMAN, "chi-huy-b", Role.CHI_HUY)
    results: list[object] = []
    barrier = threading.Barrier(2)

    def approve(actor: Actor) -> None:
        barrier.wait()
        try:
            results.append(center.approve_report(draft.report_id, draft.fingerprint, actor))
        except ReportConflictError as exc:
            results.append(exc)

    threads = [threading.Thread(target=approve, args=(x,)) for x in (a, b)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
    errors = [r for r in results if isinstance(r, ReportConflictError)]
    assert len(results) == 2
    assert len(errors) == 1
    assert "Bản này đã được duyệt lúc" in str(errors[0])
    assert _actions(center).count("REPORT:DUYET") == 1


def test_cap_shortcut_exports_latest_approved(center, operator, commander, draft):
    """GET /api/reports/cap.xml (contracts mục 0): lối tắt cho bản đã duyệt mới nhất; chưa có bản nào thì HOI_NGUOI."""
    with pytest.raises(PolicyViolationError):
        center.export_cap(commander)
    center.approve_report(draft.report_id, draft.fingerprint, commander)
    assert center.export_cap(commander) == draft.cap.xml


def test_queued_export_signs_a_report(center, operator, commander):
    """F18 hàng chờ: cán bộ trực xin xuất CAP; chỉ huy duyệt hành động chờ thì ký một bản nháp mới rồi mới xuất."""
    center.ingest(MSG_A, Channel.ZALO)
    with pytest.raises(PolicyViolationError) as err:
        center.export_cap(operator)
    action_id = err.value.pending_action_id
    assert action_id
    center.decide_pending(action_id, True, None, commander)
    tail = _actions(center)
    assert tail.index("REPORT:NHAP") < tail.index("REPORT:DUYET") < tail.index("REPORT:XUAT_CAP")
    report = next(iter(center.store.reports.values()))
    assert report.status == "da_duyet"
    assert report.approval is not None
    assert report.approval.approver_id == commander.actor_id
    _media, body = center.pending_result(action_id, operator)
    assert body == report.cap.xml


# ------------------------------------------------------------------ API (contracts/report-api.md)
def test_report_api_flow(client):
    from tests.test_api import CHI_HUY, DOI, TRUC

    submit(client, {"text": MSG_A})
    assert client.post("/api/reports/drafts", headers=DOI).status_code == 403
    created = client.post("/api/reports/drafts", headers=TRUC)
    assert created.status_code == 201
    report = created.json()
    rid, fp = report["report_id"], report["fingerprint"]
    assert report["status"] == "nhap"
    assert report["cap"]["xml"].startswith("<?xml")
    assert client.get(f"/api/reports/{rid}", headers=TRUC).json()["fingerprint"] == fp
    assert client.get("/api/reports/khong-co", headers=TRUC).status_code == 404

    export = f"/api/reports/{rid}/export"
    blocked = client.get(export, params={"format": "cap", "audience": "cap_tren"}, headers=CHI_HUY)
    assert blocked.status_code == 403
    assert blocked.json()["verdict"] == "HOI_NGUOI"
    internal = client.get(export, params={"format": "sitrep", "audience": "noi_bo"}, headers=TRUC)
    assert internal.status_code == 200
    assert "nhap-noi-bo" in internal.headers["content-disposition"]

    approve = f"/api/reports/{rid}/approve"
    assert client.post(approve, json={"fingerprint": fp}, headers=TRUC).status_code == 403
    wrong = client.post(approve, json={"fingerprint": "b" * 64}, headers=CHI_HUY)
    assert wrong.status_code == 409
    assert wrong.json()["detail"] == "Nội dung đã khác bản bạn đang xem. Tải lại rồi duyệt."
    ok = client.post(approve, json={"fingerprint": fp}, headers=CHI_HUY)
    assert ok.status_code == 200
    assert ok.json()["fingerprint"] == fp
    again = client.post(approve, json={"fingerprint": fp}, headers=CHI_HUY)
    assert again.status_code == 409
    assert again.json()["detail"].startswith("Bản này đã được duyệt lúc")

    cap = client.get(export, params={"format": "cap", "audience": "cap_tren"}, headers=CHI_HUY)
    assert cap.status_code == 200
    assert cap.headers["content-type"].startswith("application/xml")
    assert cap.text == report["cap"]["xml"]
    text = client.get(export, params={"format": "sitrep", "audience": "cap_tren"}, headers=CHI_HUY)
    assert text.headers["content-type"].startswith("text/plain")
    assert text.text == report["text_vi"]
    assert client.get("/api/reports/cap.xml", headers=CHI_HUY).text == report["cap"]["xml"]


@pytest.fixture
def client(settings, monkeypatch):
    from fastapi.testclient import TestClient

    from cuunan.api import main as api

    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def test_replayed_data_is_labelled_in_drafts_and_preview(client):
    """F04, R9: dữ liệu nạp từ kịch bản mang nhãn nguồn trong bản xem và bản nháp, tới khi làm mới dữ liệu demo."""
    from cuunan.api import main as api
    from tests.test_api import TRUC

    center = api.app.state.center
    center.mark_replay("S1-dong-dak-lak-2025-11", running=False)
    label = "Nguồn: kịch bản tổng hợp S1-dong-dak-lak-2025-11"
    assert label in client.get("/api/reports/sitrep").json()["text_vi"]
    draft = client.post("/api/reports/drafts", headers=TRUC).json()
    assert draft["scenario_source"] == "S1-dong-dak-lak-2025-11"
    assert label in draft["text_vi"]
