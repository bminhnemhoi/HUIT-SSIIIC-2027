"""F17 T009 (AC-F17-02, research R5): vòng đời ``msgType``, người gửi và điều kiện được ghi ``Actual``.

Bản CAP đầu của một đợt là ``Alert``; mỗi bản sau là ``Update`` có ``references`` "sender,identifier,sent" của bản
trước. Làm mới dữ liệu demo mở đợt mới. ``sender`` lấy từ cấu hình ``cap_sender``, không bao giờ là tên miền mẫu.
``Actual`` chỉ khi đủ bốn điều: cấu hình ``cap_status = Actual``, dữ liệu không tổng hợp, không đang phát lại, và có bản
báo cáo đã duyệt; thiếu một điều thì ghi ``Exercise`` và nhật ký ghi lý do.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from cuunan.config import Settings
from cuunan.domain.enums import Channel
from cuunan.reports import CAP_NS
from tests.report_data import signed_cap
from tests.test_center_flow import MSG_A

Q = f"{{{CAP_NS}}}"


def _export(center, actor) -> ET.Element:
    return ET.fromstring(signed_cap(center, actor))


def _ref(alert: ET.Element) -> str:
    return ",".join(alert.findtext(f"{Q}{k}") or "" for k in ("sender", "identifier", "sent"))


def test_first_alert_then_update_with_references(center, commander, clock):
    center.ingest(MSG_A, Channel.ZALO)
    first = _export(center, commander)
    assert first.findtext(f"{Q}msgType") == "Alert"
    assert first.find(f"{Q}references") is None
    clock.advance(minutes=5)
    second = _export(center, commander)
    assert second.findtext(f"{Q}msgType") == "Update"
    assert second.findtext(f"{Q}references") == _ref(first)
    assert second.findtext(f"{Q}identifier") != first.findtext(f"{Q}identifier")
    third = _export(center, commander)  # cùng giây với bản trước: mã vẫn khác, trỏ đúng bản ngay trước
    assert third.findtext(f"{Q}identifier") != second.findtext(f"{Q}identifier")
    assert third.findtext(f"{Q}references") == _ref(second)
    names = [child.tag[len(Q) :] for child in third]
    assert names.index("references") > names.index("restriction")  # CAP 1.2: references sau restriction
    entries = [e for e in center.ledger if e.action == "REPORT:XUAT_CAP"]
    assert [e.payload["msg_type"] for e in entries] == ["Alert", "Update", "Update"]
    assert entries[2].payload["references"] == [_ref(second)]
    center.reset_demo(commander)  # đợt mới
    assert _export(center, commander).findtext(f"{Q}msgType") == "Alert"


def test_identifier_uses_configured_prefix(settings, clock, commander):
    from cuunan.service import CommandCenter

    center = CommandCenter(
        settings.model_copy(update={"cap_identifier_prefix": "xa-hoa-thinh"}),
        use_configured_client=False,
        clock=clock,
    )
    assert (_export(center, commander).findtext(f"{Q}identifier") or "").startswith("xa-hoa-thinh-")


def test_sender_not_placeholder(center, commander, settings):
    assert settings.cap_sender == "ban-truc.dien-tap"
    assert _export(center, commander).findtext(f"{Q}sender") == "ban-truc.dien-tap"
    for bad in ("cuunan@example.com", "bantruc@example.org", "ban-truc.test", "x@localhost"):
        with pytest.raises(ValidationError, match="mẫu"):
            Settings(cap_sender=bad)
    with pytest.raises(ValidationError, match="identifier"):
        Settings(cap_identifier_prefix="co khoang trang")
    # Vận hành thật thì phải đặt người gửi của đơn vị, không để mặc định diễn tập
    with pytest.raises(ValidationError, match="cap_sender"):
        Settings(cap_status="Actual")
    Settings(cap_status="Actual", cap_sender="ban-chi-huy.xa-hoa-thinh")


@pytest.mark.parametrize(
    ("configured", "synthetic", "replaying", "approved", "expected"),
    [
        ("Actual", False, False, True, "Actual"),
        ("Actual", True, False, True, "Exercise"),
        ("Actual", False, True, True, "Exercise"),
        ("Actual", False, False, False, "Exercise"),
        ("Exercise", False, False, True, "Exercise"),
        ("Test", False, False, True, "Test"),
    ],
)
def test_actual_only_when_real_and_approved(configured, synthetic, replaying, approved, expected):
    from cuunan.reports import cap_status_for

    status, reason = cap_status_for(configured, synthetic=synthetic, replaying=replaying, approved=approved)
    assert status == expected
    assert (reason is None) == (status == configured)  # hạ xuống Exercise thì phải nói vì sao


def test_actual_only_through_an_approved_report(settings, clock, commander):
    """Cấu hình Actual, dữ liệu khai báo thật, không phát lại: chưa có bản đã duyệt thì không có tệp nào ra ngoài (403
    của POL-006); qua bản đã duyệt thì đủ bốn điều kiện và bản CAP mang Actual, không có lý do hạ mức."""
    from cuunan.policy.engine import PolicyViolationError
    from cuunan.service import CommandCenter

    real = settings.model_copy(
        update={"cap_status": "Actual", "cap_sender": "ban-chi-huy.xa-hoa-thinh", "data_synthetic": False}
    )
    center = CommandCenter(real, use_configured_client=False, clock=clock)
    with pytest.raises(PolicyViolationError):
        center.export_cap(commander)
    assert "REPORT:XUAT_CAP" not in [e.action for e in center.ledger]
    assert _export(center, commander).findtext(f"{Q}status") == "Actual"
    entry = next(e for e in center.ledger if e.action == "REPORT:XUAT_CAP")
    assert entry.payload["status"] == "Actual"
    assert entry.payload["status_reason"] is None


def test_replayed_data_is_never_actual(settings, clock, commander):
    """Dữ liệu từ kịch bản phát lại là tổng hợp dù cấu hình khai báo dữ liệu thật (F04).

    Cấu hình giữ Exercise ở đây: với Actual, POL-011 không cho làm mới dữ liệu (đúng ý luật đó).
    """
    from cuunan.service import CommandCenter

    real_data = settings.model_copy(update={"data_synthetic": False})
    center = CommandCenter(real_data, use_configured_client=False, clock=clock)
    assert not center.data_synthetic
    center.mark_replay("S1-dong-dak-lak-2025-11", running=True)
    assert center.data_synthetic
    assert center.replay_running
    center.mark_replay("S1-dong-dak-lak-2025-11", running=False)
    assert center.data_synthetic  # phát xong, dữ liệu kịch bản vẫn nằm trong kho
    center.reset_demo(commander)
    assert not center.data_synthetic  # làm mới xóa dữ liệu kịch bản


def test_replay_runner_marks_its_data(settings, commander):
    """Trình phát lại báo cho trung tâm: sau một buổi phát, cấu hình Actual vẫn ra Exercise kèm lý do dữ liệu tổng hợp."""
    from cuunan.replay import ReplayRunner, load_scenario
    from cuunan.service import CommandCenter
    from tests.test_replay import _write_scenario

    _write_scenario(settings.data_dir)
    real = settings.model_copy(
        update={"cap_status": "Actual", "cap_sender": "ban-chi-huy.xa-hoa-thinh", "data_synthetic": False}
    )
    center = CommandCenter(real, use_configured_client=False)
    ReplayRunner(center).run_sync(load_scenario(real.data_dir, "T1"))
    assert center.data_scenario == "T1"
    assert not center.replay_running
    assert _export(center, commander).findtext(f"{Q}status") == "Exercise"
    entry = next(e for e in center.ledger if e.action == "REPORT:XUAT_CAP")
    assert "dữ liệu tổng hợp" in entry.payload["status_reason"]


def test_times_in_the_outgoing_report_are_vietnam_time(center, commander, clock):
    """Đồng hồ máy chủ chạy UTC. Bản gửi cấp trên ghi giờ Việt Nam, và CAP 1.2 không nhận "+00:00" cho giờ UTC."""
    clock.t = datetime(2025, 11, 19, 18, 30, tzinfo=UTC)  # 01:30 ngày 20/11 ở Việt Nam
    first = _export(center, commander)
    assert first.findtext(f"{Q}sent") == "2025-11-20T01:30:00+07:00"
    second = _export(center, commander)
    assert second.findtext(f"{Q}references") == _ref(first)
    report = center.create_report(commander)
    assert "Thời điểm: 01:30 ngày 20/11/2025 (giờ Việt Nam)" in report.text_vi
    center.approve_report(report.report_id, report.fingerprint, commander)
    with pytest.raises(ValueError, match="đã được duyệt lúc 01:30"):
        center.approve_report(report.report_id, report.fingerprint, commander)
