"""F17 T027 (AC-F17-13, US6; cần F02-T039): báo cáo và CAP mang neo nhật ký; đối chiếu nêu bản ghi đầu tiên bị sửa.

Neo là số thứ tự và băm của bản ghi cuối của nhật ký lúc lập báo cáo, kèm thời điểm lấy neo. Neo nằm trong bảng dấu vết
nên người duyệt cũng duyệt neo. Bản CAP ghi neo trong phần tử ``note``. Điểm đối chiếu trả kết quả ``check_anchor`` của
F02 cùng số thứ tự bản ghi đầu tiên bị sửa lấy từ kiểm chứng chuỗi (contracts/report-api.md mục 5).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from cuunan.domain.enums import Channel
from cuunan.reports import CAP_NS
from cuunan.reports.sitrep import anchor_line_vi
from tests.intake_helpers import submit
from tests.test_center_flow import MSG_A, MSG_B

Q = f"{{{CAP_NS}}}"


@pytest.fixture
def report(center, operator):
    center.ingest(MSG_A, Channel.ZALO)
    center.ingest(MSG_B, Channel.SMS)
    return center.create_report(operator)


def test_report_prints_anchor_and_time(center, report):
    nhap = next(e for e in center.ledger if e.action == "REPORT:NHAP")
    before = center.ledger.at(nhap.seq - 1)
    assert before is not None
    assert report.ledger_anchor is not None
    assert (report.ledger_anchor.seq, report.ledger_anchor.hash) == (before.seq, before.hash)
    assert report.anchor_taken_at == report.created_at
    assert anchor_line_vi({"seq": before.seq, "hash": before.hash}) in report.text_vi
    assert (
        f"Thời điểm: {report.created_at:%H:%M} ngày {report.created_at:%d/%m/%Y} (giờ Việt Nam)"
        in report.text_vi
    )
    note = ET.fromstring(report.cap.xml).findtext(f"{Q}note") or ""
    assert f"#{before.seq}" in note
    assert before.hash in note  # băm đầy đủ: bên nhận đối chiếu được với bản xuất nhật ký
    assert report.anchor_taken_at.isoformat(timespec="seconds") in note
    names = [child.tag[len(Q) :] for child in ET.fromstring(report.cap.xml)]
    assert (
        names.index("restriction") < names.index("note") < names.index("info")
    )  # CAP 1.2: note trước references


def test_anchor_check_ok(center, report):
    center.ingest(
        "Cứu với, nhà tôi ở thôn Phú Thứ xã Hòa Thịnh, nước ngập tới cổ", Channel.SMS
    )  # nhật ký ghi tiếp
    result = center.check_report_anchor(report.report_id)
    assert result["result"] == "ok"
    assert result["first_bad_seq"] is None
    assert result["anchor"] == report.ledger_anchor.model_dump()
    assert result["message_vi"] == f"Nhật ký khớp neo #{report.ledger_anchor.seq}."


def test_tampered_ledger_reports_first_bad_entry(center, report):
    anchor_seq = report.ledger_anchor.seq
    target = 2
    assert target < anchor_seq
    forged = center.ledger._entries[target].model_copy(update={"payload": {"sua": "sau khi lập báo cáo"}})
    center.ledger._entries[target] = forged
    result = center.check_report_anchor(report.report_id)
    assert result["result"] == "mismatch"
    assert result["first_bad_seq"] == target
    assert (
        result["message_vi"] == f"Nhật ký không khớp neo #{anchor_seq}; bản ghi đầu tiên bị sửa: #{target}."
    )


def test_truncated_ledger_reports_missing(center, report):
    anchor_seq = report.ledger_anchor.seq
    del center.ledger._entries[anchor_seq:]  # cắt đuôi, kể cả bản ghi được neo
    result = center.check_report_anchor(report.report_id)
    assert result["result"] == "missing"
    assert result["first_bad_seq"] is None
    assert result["message_vi"] == f"Nhật ký thiếu bản ghi #{anchor_seq} được neo trong báo cáo."


def test_anchor_check_api(settings, monkeypatch):
    from fastapi.testclient import TestClient

    from cuunan.api import main as api
    from tests.test_api import DOI, TRUC

    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as client:
        submit(client, {"text": MSG_A})
        rid = client.post("/api/reports/drafts", headers=TRUC).json()["report_id"]
        ok = client.get(f"/api/reports/{rid}/anchor-check", headers=TRUC)
        assert ok.status_code == 200
        assert ok.json()["result"] == "ok"
        assert client.get(f"/api/reports/{rid}/anchor-check", headers=DOI).status_code == 403
        assert client.get("/api/reports/khong-co/anchor-check", headers=TRUC).status_code == 404
