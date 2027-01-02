"""F13: bật/tắt đánh giá độc lập lúc đang chạy, chỉ ở máy chủ.

Buổi demo Chung kết để chế độ này tắt và chỉ bật cho một ca. Bật lúc đang chạy chỉ áp cho sự vụ tạo SAU khi bật: lúc
bật chụp tập mã sự vụ đang có, ca thuộc tập đó (kể cả khi tin mới gộp vào) giữ nguyên đề xuất của máy. Tắt thì mọi ca
hiện đủ ngay; bản ghi đánh giá và thống kê bất đồng giữ nguyên. Bật bằng cấu hình giữ hành vi cũ: áp cho mọi ca, và
lệnh tắt trả 409 nói rõ phải đổi cấu hình.
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.auth.permissions import PERMISSIONS
from cuunan.domain.enums import Channel, Priority, Role, SenderKind
from cuunan.service import CommandCenter
from tests.test_api import CHI_HUY, DOI, TRUC
from tests.test_center_flow import MSG_A, MSG_B

BLIND_P1 = (
    "Cứu với, cả nhà 3 người đang mắc kẹt trên mái, nước đang lên nhanh, "
    "thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên"
)
MODE = "/api/blind-assessment/mode"
MODE_OFF = {"on": False, "since": None, "changed_by_role": None, "source": None}
LEAK_MARKERS = ("R_TINH_MANG", "xếp mức P")


@pytest.fixture
def api_client(settings, monkeypatch):
    """API với cấu hình mặc định: ``CUUNAN_BLIND_ASSESSMENT`` tắt."""
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _actions(client: TestClient, seen: int) -> list[dict]:
    return client.get("/api/ledger", params={"limit": 5000}).json()[seen:]


def _assert_no_proposal(view: dict) -> None:
    assert view["priority"] is None
    assert view["rationale_vi"] is None
    assert view["rule_hits"] == []
    assert view["blind_pending"] is True


def _row(rows: list[dict], incident_id: str) -> dict:
    return next(r for r in rows if r["incident_id"] == incident_id)


# ------------------------------------------------------------------ chế độ: đọc và ghi
def test_mode_get_defaults_off_without_identity(api_client):
    """GET không cần danh tính; chưa ai bật thì ``on`` sai, không có nguồn."""
    r = api_client.get(MODE)
    assert r.status_code == 200
    assert r.json() == MODE_OFF


def test_mode_get_reports_configured_switch(settings, clock):
    """Bật bằng cấu hình: nguồn ``cau_hinh``, không có công tắc lúc chạy."""
    center = CommandCenter(
        settings.model_copy(update={"blind_assessment": True}), use_configured_client=False, clock=clock
    )
    assert center.blind.mode() == {
        "on": True,
        "since": None,
        "changed_by_role": None,
        "source": "cau_hinh",
    }


def test_commander_turns_mode_on_and_it_is_logged_and_announced(api_client):
    seen = len(api_client.get("/api/ledger", params={"limit": 5000}).json())
    r = api_client.post(MODE, json={"on": True, "reason": "diễn tập ca kẹt mái"}, headers=CHI_HUY)
    assert r.status_code == 200, r.text
    body = r.json()
    assert (body["on"], body["source"], body["changed_by_role"]) == (True, "cong_tac", "chi_huy")
    assert body["since"]
    assert api_client.get(MODE).json() == body  # GET trả cùng dạng, không cần danh tính

    added = _actions(api_client, seen)
    assert [e["action"] for e in added] == ["BLIND_MODE_ON"]
    assert added[0]["incident_id"] is None  # không gắn ca: vẫn hiện khi có ca đang che
    assert added[0]["payload"] == {"reason": "diễn tập ca kẹt mái", "role": "chi_huy"}

    events = [e for e in api_client.app.state.center.store.events_since(0) if e.kind == "blind_mode"]
    assert events
    assert events[-1].data["on"] is True
    assert "reason" not in events[-1].data  # SSE không kèm lý do


@pytest.mark.parametrize("who", [TRUC, DOI], ids=["truc_xa", "doi_truong"])
def test_mode_change_refused_for_other_roles(api_client, who):
    """Quyền mới ``blind.mode`` chỉ người chỉ huy; sai vai 403 và đúng một ``AUTH:TU_CHOI``."""
    assert PERMISSIONS["blind.mode"].roles == (Role.CHI_HUY,)
    seen = len(api_client.get("/api/ledger", params={"limit": 5000}).json())
    r = api_client.post(MODE, json={"on": True, "reason": "bật thử"}, headers=who)
    assert r.status_code == 403, r.text
    assert r.json()["op"] == "blind.mode"
    added = _actions(api_client, seen)
    assert [e["action"] for e in added] == ["AUTH:TU_CHOI"]
    assert added[0]["payload"]["required_roles"] == ["chi_huy"]
    assert api_client.get(MODE).json() == MODE_OFF


@pytest.mark.parametrize("reason", ["", "   ", "​​"])
def test_blank_or_invisible_reason_is_refused(api_client, reason):
    """Lý do rỗng hoặc chỉ ký tự vô hình: 409 như nút dừng tự động hóa, không đổi gì."""
    seen = len(api_client.get("/api/ledger", params={"limit": 5000}).json())
    r = api_client.post(MODE, json={"on": True, "reason": reason}, headers=CHI_HUY)
    assert r.status_code == 409, r.text
    assert api_client.get(MODE).json() == MODE_OFF
    assert len(_actions(api_client, seen)) == 0


def test_repeating_the_same_state_does_not_log_again(api_client):
    api_client.post(MODE, json={"on": True, "reason": "bật lần đầu"}, headers=CHI_HUY)
    seen = len(api_client.get("/api/ledger", params={"limit": 5000}).json())
    assert (
        api_client.post(MODE, json={"on": True, "reason": "bật lần hai"}, headers=CHI_HUY).status_code == 200
    )
    assert _actions(api_client, seen) == []

    api_client.post(MODE, json={"on": False, "reason": "tắt lần đầu"}, headers=CHI_HUY)
    seen = len(api_client.get("/api/ledger", params={"limit": 5000}).json())
    assert (
        api_client.post(MODE, json={"on": False, "reason": "tắt lần hai"}, headers=CHI_HUY).status_code == 200
    )
    assert _actions(api_client, seen) == []

    actions = [e["action"] for e in api_client.get("/api/ledger").json()]
    assert actions.count("BLIND_MODE_ON") == 1
    assert actions.count("BLIND_MODE_OFF") == 1


def test_off_is_refused_when_the_configuration_enables_it(settings, monkeypatch):
    cfg = settings.model_copy(update={"blind_assessment": True})
    monkeypatch.setattr(api, "get_settings", lambda: cfg)
    with TestClient(api.app) as c:
        r = c.post(MODE, json={"on": False, "reason": "tắt thử"}, headers=CHI_HUY)
        assert r.status_code == 409, r.text
        assert "CUUNAN_BLIND_ASSESSMENT" in r.json()["detail"]
        assert c.get(MODE).json()["on"] is True


# ------------------------------------------------------------------ phạm vi: ca cũ, ca mới
def test_incident_created_before_switch_stays_visible(center, commander):
    old = center.ingest(BLIND_P1, Channel.ZALO)
    assert old.priority == "P1"
    center.blind.set_mode(True, "bật cho ca mới", commander)

    row = _row(center.queue(), old.incident_id)
    assert row["priority"] == "P1"
    assert row["blind_pending"] is False  # không lên nhóm "Chờ bạn đánh giá"
    detail = center.incident_detail(old.incident_id, None)
    assert detail["priority"] == "P1"
    assert "TRIAGE" in {e["action"] for e in detail["ledger"]}


def test_incident_created_after_switch_is_masked_everywhere(center, commander):
    center.blind.set_mode(True, "bật cho ca mới", commander)
    new = center.ingest(BLIND_P1, Channel.ZALO, phone="0900000310")

    # danh sách
    _assert_no_proposal(_row(center.queue(), new.incident_id))

    # chi tiết và nhật ký trong chi tiết
    detail = center.incident_detail(new.incident_id, "truc-xa-b")
    _assert_no_proposal(detail)
    text = json.dumps(detail, ensure_ascii=False)
    assert not [m for m in LEAK_MARKERS if m in text]
    assert "TRIAGE" not in {e["action"] for e in detail["ledger"]}

    # SSE
    events = [
        e
        for e in center.store.events_since(0)
        if e.kind == "incident.upserted" and e.data["incident_id"] == new.incident_id
    ]
    assert events
    assert all(e.data["priority"] is None for e in events)

    # nhật ký chung: dòng của ca đang che bị lọc, dòng chế độ (không gắn ca) vẫn hiện
    entries = center.blind.visible_ledger(list(center.ledger), None)
    assert not [
        e for e in entries if e.incident_id == new.incident_id and e.action in {"TRIAGE", "PRIORITY_OVERRIDE"}
    ]
    mode_entries = [e for e in entries if e.action == "BLIND_MODE_ON"]
    assert mode_entries
    assert mode_entries[0].incident_id is None


def test_assessment_reveals_the_new_incident(center, commander, operator):
    center.blind.set_mode(True, "bật cho ca mới", commander)
    new = center.ingest(BLIND_P1, Channel.ZALO)

    view = center.blind.assess(new.incident_id, Priority.P2, operator)
    assert view["priority"] == "P1"
    assert view["blind_pending"] is False
    assert view["blind"]["system_proposal"] == "P1"
    row = _row(center.queue(operator.actor_id), new.incident_id)
    assert row["priority"] == "P1"
    assert row["blind_pending"] is False


def test_assess_refused_for_incident_that_predates_the_switch(center, commander, operator):
    old = center.ingest(BLIND_P1, Channel.ZALO)
    center.blind.set_mode(True, "bật cho ca mới", commander)
    with pytest.raises(ValueError):
        center.blind.assess(old.incident_id, Priority.P2, operator)


def test_new_message_fused_into_old_incident_does_not_hide_it(center, clock, commander):
    old = center.ingest(MSG_A, Channel.ZALO)
    assert old.priority == "P1"
    center.blind.set_mode(True, "bật cho ca mới", commander)

    clock.advance(minutes=20)
    again = center.ingest(MSG_B, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN)
    assert again.merged
    assert again.incident_id == old.incident_id
    row = _row(center.queue(), old.incident_id)
    assert row["priority"] == "P1"
    assert row["blind_pending"] is False


# ------------------------------------------------------------------ tắt, làm mới, chế độ chưa bật
def test_off_reveals_everything_and_keeps_records_and_stats(center, commander, operator):
    center.blind.set_mode(True, "bật cho ca mới", commander)
    new = center.ingest(BLIND_P1, Channel.ZALO)
    center.blind.assess(new.incident_id, Priority.P1, operator)
    center.blind.finalize(new.incident_id, "system", "", operator)
    stats_before = center.blind.stats()

    center.blind.set_mode(False, "hết ca thử", commander)
    row = _row(center.queue(), new.incident_id)
    assert row["priority"] == "P1"
    assert "blind_pending" not in row
    assert center.blind.stats() == stats_before
    assert stats_before["n"] == 1
    actions = {e.action for e in center.ledger.for_incident(new.incident_id)}
    assert {"BLIND_ASSESSMENT", "BLIND_REVEAL"} <= actions
    assert [e.action for e in center.ledger].count("BLIND_MODE_OFF") == 1
    assert center.ledger.verify()


def test_demo_reset_returns_to_the_configured_value(center, commander):
    center.blind.set_mode(True, "bật thử", commander)
    assert center.blind.mode()["on"] is True
    center.reset_demo(commander)
    assert center.blind.mode() == MODE_OFF


def test_mode_never_on_output_unchanged(center):
    r = center.ingest(BLIND_P1, Channel.ZALO)
    assert center.blind.mode() == MODE_OFF
    row = _row(center.queue(), r.incident_id)
    assert row["priority"] == "P1"
    assert "blind_pending" not in row
    detail = center.incident_detail(r.incident_id, None)
    assert detail["priority"] == "P1"
    assert "TRIAGE" in {e["action"] for e in detail["ledger"]}
