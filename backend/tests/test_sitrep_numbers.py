"""F17 T001 (AC-F17-01, AC-F17-04, AC-F17-05): mọi con số của báo cáo nhanh khớp kho.

Phép đếm kỳ vọng viết riêng trong kiểm thử theo định nghĩa ở data-model.md mục 1, không gọi lại mã đang kiểm.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from cuunan.api.main import sitrep
from cuunan.domain.enums import Channel, Priority
from cuunan.domain.models import MODEL_TEXT_LABEL, SitRep, model_written_part
from cuunan.reports import sitrep_numbers
from tests.conftest import T0
from tests.report_data import S, incident, twelve_p1_store
from tests.test_center_flow import MSG_A

OPEN_EXCLUDED = {S.RESOLVED, S.REJECTED}
WITH_TEAM = {S.ASSIGNED, S.EN_ROUTE}


def _expected(incs, teams, now) -> dict:
    """Đếm theo bảng data-model mục 1, bằng vòng lặp thường."""
    opened = [i for i in incs if i.state not in OPEN_EXCLUDED]
    by_priority: dict[str, int] = {}
    by_commune: dict[str, int] = {}
    vulnerable: dict[str, int] = {}
    people = 0
    p1_waiting = []
    for i in opened:
        if i.triage is not None:
            by_priority[i.triage.category.value] = by_priority.get(i.triage.category.value, 0) + 1
        name = i.location.commune_name or "Chưa rõ vị trí"
        by_commune[name] = by_commune.get(name, 0) + 1
        for v in i.vulnerable:
            vulnerable[v.value] = vulnerable.get(v.value, 0) + 1
        if i.state not in WITH_TEAM and i.people_count:
            people += i.people_count
        if i.triage is not None and i.triage.category == Priority.P1 and i.state not in WITH_TEAM:
            p1_waiting.append(i)
    by_state: dict[str, int] = {}
    for i in incs:
        by_state[i.state.value] = by_state.get(i.state.value, 0) + 1
    waits = [(now - i.first_reported_at).total_seconds() / 60 for i in p1_waiting]
    return {
        "at": now.isoformat(),
        "incidents_total": len(incs),
        "incidents_open": len(opened),
        "resolved": len([i for i in incs if i.state == S.RESOLVED]),
        "rejected": len([i for i in incs if i.state == S.REJECTED]),
        "reports_total": sum(len(i.report_ids) for i in incs),
        "by_priority": by_priority,
        "by_state": by_state,
        "by_commune": by_commune,
        "people_waiting_known": people,
        "vulnerable": vulnerable,
        "p1_unassigned": len(p1_waiting),
        "oldest_p1_wait_min": round(max(waits)) if waits else 0,
        "need_location": len([i for i in incs if i.state == S.NEED_INFO]),
        "escalated": len([i for i in incs if i.state == S.ESCALATED]),
        "teams_total": len(teams),
        "teams_busy": len([t for t in teams if t.status.value == "dang_lam_nhiem_vu"]),
    }


def test_every_number_matches_store():
    incs, teams = twelve_p1_store()
    numbers = sitrep_numbers(incs, teams, T0)
    expected = _expected(incs, teams, T0)
    for key, want in expected.items():
        assert numbers[key] == want, key
    # AC-F17-01 nói rõ: 12 P1 đang mở, 3 chưa có đội
    assert numbers["by_priority"]["P1"] == 12
    assert numbers["p1_unassigned"] == 3
    assert numbers["oldest_p1_wait_min"] == 70


def test_empty_store_numbers_zero():
    numbers = sitrep_numbers([], [], T0)
    for key, value in numbers.items():
        if key == "at":
            continue
        assert value in (0, {}), key


def test_numbers_at_creation_time():
    incs, teams = twelve_p1_store()
    first = sitrep_numbers(incs, teams, T0)
    later = T0 + timedelta(minutes=10)
    incs.append(incident(S.TRIAGED, Priority.P1, minutes_ago=5))
    second = sitrep_numbers(incs, teams, later)
    assert (first["at"], second["at"]) == (T0.isoformat(), later.isoformat())
    assert second["p1_unassigned"] == first["p1_unassigned"] + 1
    assert second["oldest_p1_wait_min"] == first["oldest_p1_wait_min"] + 10


# ------------------------------------------------------------------ T002 (GĐ1): ESCALATED, câu chữ khi kho trống, nhãn
def test_p1_unassigned_includes_escalated():
    """R9: "P1 chưa có đội" cùng tập với bàn trực (F12), gồm cả P1 đã đề nghị cấp trên hỗ trợ; có số riêng cho phần đó."""
    from cuunan.reports import sitrep_text

    incs = [
        incident(S.TRIAGED, Priority.P1, minutes_ago=10),
        incident(S.ESCALATED, Priority.P1, minutes_ago=50),
        incident(S.ESCALATED, Priority.P2, minutes_ago=50),
        incident(S.ASSIGNED, Priority.P1),
    ]
    numbers = sitrep_numbers(incs, [], T0)
    assert numbers["p1_unassigned"] == 2
    assert numbers["p1_escalated"] == 1
    assert numbers["escalated"] == 2
    assert numbers["oldest_p1_wait_min"] == 50
    text = sitrep_text(numbers)
    assert "P1 chưa có đội: 2" in text
    assert "trong đó đã đề nghị cấp trên hỗ trợ: 1" in text


def test_commune_name_ending_in_a_digit_is_not_run_into_its_count():
    """ "Xã Phú Hòa 1 5" đọc thành xã "Phú Hòa 15"; giờ báo cáo là câu chữ, không phải chuỗi cho máy."""
    from cuunan.reports import sitrep_text

    numbers = sitrep_numbers([], [], T0) | {"by_commune": {"Xã Phú Hòa 1": 5, "Xã Hòa Thịnh": 9}}
    text = sitrep_text(numbers | {"at": "2025-11-20T22:21:18.813000+00:00"})
    assert "Theo xã/phường: Xã Phú Hòa 1: 5; Xã Hòa Thịnh: 9." in text
    assert "Thời điểm: 05:21 ngày 21/11/2025 (giờ Việt Nam)" in text


def test_empty_store_text_complete():
    """AC-F17-04: kho trống thì mục nào cũng có câu trọn vẹn; danh sách rỗng ghi "chưa có", không bỏ số mục."""
    from cuunan.reports import sitrep_text

    text = sitrep_text(sitrep_numbers([], [], T0))
    assert "Theo xã/phường: ." not in text
    assert "Theo xã/phường: chưa có." in text
    assert "nhóm dễ tổn thương: chưa có." in text
    items = [line.split(".", 1)[0] for line in text.splitlines() if line[:1].isdigit()]
    assert items == [str(k) for k in range(1, len(items) + 1)], items  # không nhảy số mục
    for line in text.splitlines():
        assert not line.rstrip().endswith((": .", ":", ";", ",")), line


def test_mode_and_replay_labels():
    """T005: nhãn chế độ vận hành (F19); đang phát lại thì ghi rõ nguồn là kịch bản tổng hợp (F04, R9)."""
    from cuunan.reports import sitrep_text

    numbers = sitrep_numbers([], [], T0)
    live = sitrep_text(numbers, mode="OFFLINE")
    assert "Chế độ vận hành: OFFLINE" in live
    assert "kịch bản tổng hợp" not in live
    replay = sitrep_text(numbers, mode="OFFLINE", scenario="S1-dong-dak-lak-2025-11")
    assert "Nguồn: kịch bản tổng hợp S1-dong-dak-lak-2025-11, không phải tình hình thật." in replay


def test_sitrep_endpoint_carries_mode_and_escalated(settings, monkeypatch):
    from fastapi.testclient import TestClient

    from cuunan.api import main as api

    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as client:
        body = client.get("/api/reports/sitrep").json()
    assert body["numbers"]["p1_escalated"] == 0
    assert f"Chế độ vận hành: {settings.mode.value}" in body["text_vi"]
    assert body["numbers"]["at"].endswith("+07:00")  # đồng hồ máy chủ chạy UTC, người trực đọc giờ Việt Nam


def test_manual_merge_is_counted_once():
    """Hai sự vụ gộp tay thành một: báo cáo gửi cấp trên không đếm tin hai lần, không ghi sự vụ bị gộp là "đã đóng"."""
    kept, absorbed = incident(S.TRIAGED, Priority.P1), incident(S.REJECTED, Priority.P1)
    kept.report_ids = [*kept.report_ids, *absorbed.report_ids]
    absorbed.merged_into = kept.incident_id

    numbers = sitrep_numbers([kept, absorbed], [], T0)

    assert numbers["reports_total"] == len(kept.report_ids)
    assert numbers["incidents_total"] == 1
    assert numbers["rejected"] == 0
    assert numbers["by_state"] == {"TRIAGED": 1}


# --- dòng DIỄN TẬP (F17 T034, FR-016) --------------------------------------------------------------------------------
DRILL = "DIỄN TẬP: không phải tình hình thật"
REAL = {"cap_status": "Actual", "cap_sender": "ban-chi-huy.xa-hoa-thinh", "data_synthetic": False}


@pytest.mark.parametrize(
    ("change", "drill"),
    [
        ({}, True),  # tin gõ tay trên bàn trực thử, không nạp kịch bản nào
        ({"cap_status": "Actual"}, True),  # quên đổi cấu hình: dữ liệu tổng hợp thì CAP vẫn Exercise
        (REAL, False),
    ],
    ids=["du_lieu_thu", "du_lieu_thu_cau_hinh_Actual", "van_hanh_that"],
)
def test_drill_banner_only_in_drill_room(settings, clock, commander, change, drill):
    """Bản xem, bản nháp, bản chỉ huy đã duyệt rồi xuất cùng một dòng đầu, và luôn đi cùng trạng thái của bản CAP."""
    from cuunan.service import CommandCenter

    center = CommandCenter(settings.model_copy(update=change), use_configured_client=False, clock=clock)
    center.ingest(MSG_A, Channel.ZALO)
    assert center.data_scenario is None
    report = center.create_report(commander)
    center.approve_report(report.report_id, report.fingerprint, commander)
    exported = center.export_report(report.report_id, "sitrep", "cap_tren", commander)[1]
    assert report.cap.status == ("Exercise" if drill else "Actual")
    for text in (sitrep(center, commander)["text_vi"], report.text_vi, exported):
        assert (text.splitlines()[0] == DRILL) is drill
        assert text.count("DIỄN TẬP") == int(drill)
    # Dòng này nằm trong phần chỉ huy ký
    stored = center.get_report(report.report_id)
    assert exported == stored.text_vi
    assert SitRep.model_validate(stored.model_dump(mode="json")).fingerprint == report.fingerprint


def test_drill_banner_while_a_scenario_plays_on_a_real_station(settings, clock, commander):
    from cuunan.service import CommandCenter

    center = CommandCenter(settings.model_copy(update=REAL), use_configured_client=False, clock=clock)
    center.mark_replay("S1-dong-dak-lak-2025-11", running=True)
    report = center.create_report(commander)
    assert (report.text_vi.splitlines()[0], report.cap.status) == (DRILL, "Exercise")


@pytest.mark.parametrize("body", [None, "1. Đã tiếp nhận các tin."], ids=["van_mau", "mo_hinh_viet_lai"])
def test_no_template_or_rewrite_can_drop_the_drill_banner(body):
    """Dòng do hệ thống ghi trước tiêu đề của mẫu, nên mẫu nào và phần thân nào cũng không bỏ được."""
    from cuunan.reports import sitrep_text
    from cuunan.reports.template import SitrepTemplate

    bare = SitrepTemplate.model_validate(
        {
            "template_id": "mau-rieng",
            "title": "TỜ TRÌNH — {area}",
            "sections": [{"id": "mot", "text": "Đang mở {incidents_open} sự vụ."}],
            "footer": "Hết.",
        }
    )
    numbers = sitrep_numbers([], [], T0)
    text = sitrep_text(
        numbers, area="Xã A", template=bare, body=body, body_label=MODEL_TEXT_LABEL, drill=True
    )
    assert text.splitlines()[:2] == [DRILL, "TỜ TRÌNH — Xã A"]
    assert "DIỄN TẬP" not in sitrep_text(
        numbers, area="Xã A", template=bare, body=body, body_label=MODEL_TEXT_LABEL
    )
    if body is not None:
        assert (model_written_part(text) or "").strip() == body  # dòng đầu không bị tính là văn của mô hình
