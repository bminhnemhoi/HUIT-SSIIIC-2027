"""F14 User Story 6 (GĐ1): thẻ chuyển giao cho đúng nơi tiếp nhận (AC-F14-20, FR-018; issue #13 mục 6.5).

Hệ thống gợi ý nơi tiếp nhận theo bảng chuyển đúng nơi đã được Vai A duyệt (``data/reference/handover_targets.json``)
và lập thẻ gồm vị trí, số người, mức nguy hiểm, bằng chứng, độ tin cậy, kèm số gọi. Hệ thống KHÔNG tự gọi, không tự
gửi: thẻ không sinh tin nào trong hộp thư đi và không có bản ghi nào cho tới khi cán bộ bấm "Đã chuyển". Lúc đó nhật
ký ghi ``HANDOVER`` với nơi nhận, người chuyển, thời điểm; sự vụ vẫn được theo dõi (không đổi trạng thái).

Bảng chưa được duyệt thì không dùng (research.md của F14, câu hỏi 4): thẻ bị từ chối với lời nhắn tiếng Việt.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.auth.permissions import RoleDeniedError
from cuunan.domain.enums import ActorKind, Channel, Hazard, IncidentState, Role, SenderKind
from cuunan.domain.state_machine import Actor
from tests.intake_helpers import deliver

S = IncidentState
PHONE = "0900000456"
MEDICAL = f"Cứu với, vợ em đau bụng sanh, chảy máu nhiều, nhà ở thôn Mỹ Xuân xã Hòa Thịnh, nước ngập tới cửa. SĐT {PHONE}"
FOOD = "Thôn Phú Thứ xã Tây Hòa cả xóm hết gạo, hết nước uống 2 ngày rồi, nhà em có 5 người"
TABLE = {
    "version": "handover-test-1",
    "source": "issue #13 mục 6.5",
    "approved_by": "chi-huy-a",
    "approved_on": "2026-12-11",
    "targets": [
        {
            "target": "115",
            "name_vi": "Cấp cứu 115",
            "call": "115",
            "hazards": ["cap_cuu_y_te"],
            "note_vi": "Khi cần xe cấp cứu hoặc chuyển viện; ca nhẹ báo trạm y tế xã.",
        },
        {
            "target": "114",
            "name_vi": "Cứu nạn, cứu hộ 114",
            "call": "114",
            "hazards": [],
            "note_vi": "Cháy, sập nhà.",
        },
        {"target": "113", "name_vi": "Công an 113", "call": "113", "hazards": [], "note_vi": "An ninh."},
        {
            "target": "UBND_XA",
            "name_vi": "UBND xã (Mặt trận, Chữ thập đỏ)",
            "call": "0900000900",
            "hazards": ["thieu_nhu_yeu_pham"],
            "note_vi": "Thiếu lương thực, nước; đối chiếu sổ hộ trước.",
        },
    ],
}


@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _write_table(settings, table=TABLE):
    path = settings.data_dir / "reference" / "handover_targets.json"
    path.write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")
    return path


def _ingest(center, text):
    return center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id


def test_handover_card_never_auto_calls(center, settings, operator):
    _write_table(settings)
    iid = _ingest(center, MEDICAL)
    inc = center.incident(iid)
    assert Hazard.CAP_CUU_Y_TE in inc.hazards
    outbox, ledger, state = len(center.store.outbox), len(center.ledger), inc.state

    card = center.handover_card(iid, operator)

    assert card["target"] == "115"
    assert card["call"] == "115"
    assert card["table_version"] == "handover-test-1"
    assert card["handed_over_by"] is None
    assert card["at"] is None
    summary = card["summary_vi"]
    for part in ("Hòa Thịnh", "P1", "cấp cứu y tế", "Độ tin cậy", "Bằng chứng"):
        assert part in summary, part
    assert PHONE not in json.dumps(card, ensure_ascii=False)  # không lộ số người báo
    # Mã bằng chứng sinh ngẫu nhiên, có lúc toàn chữ số nên trông như số điện thoại
    assert not re.search(r"0\d{9}", re.sub(r"ev-\w+", "", summary))
    # không tự gọi, không tự gửi, không ghi gì: chỉ là gợi ý cho người
    assert len(center.store.outbox) == outbox
    assert len(center.ledger) == ledger
    assert center.incident(iid).state == state


def test_food_shortage_goes_to_the_commune(center, settings, operator):
    _write_table(settings)
    card = center.handover_card(_ingest(center, FOOD), operator)
    assert card["target"] == "UBND_XA"
    assert card["call"] == "0900000900"


def test_no_matching_need_gives_no_suggestion_but_lists_the_approved_targets(center, settings, operator):
    """Cháy, sập nhà, an ninh chưa có trong loại nguy hiểm trích xuất được: hệ thống không đoán, người tự chọn nơi."""
    _write_table(settings)
    iid = _ingest(center, "Nhà em ở thôn Phú Thứ xã Tây Hòa nước vào sân rồi, chưa sao nhưng lo quá")
    card = center.handover_card(iid, operator)
    assert card["target"] is None
    assert [t["target"] for t in card["targets"]] == ["115", "114", "113", "UBND_XA"]


def test_handover_is_logged_when_a_person_confirms(center, settings, clock, operator):
    _write_table(settings)
    iid = _ingest(center, MEDICAL)
    state = center.incident(iid).state
    outbox = len(center.store.outbox)

    card = center.record_handover(iid, "115", operator, note="đã gọi 115, xe xuất phát")

    assert card["handed_over_by"] == operator.actor_id
    assert card["at"] == clock.t.isoformat()
    [entry] = [e for e in center.ledger.for_incident(iid) if e.action == "HANDOVER"]
    assert entry.actor_id == operator.actor_id
    assert entry.at == clock.t
    assert entry.payload["target"] == "115"
    assert entry.payload["handed_over_by"] == operator.actor_id
    assert entry.payload["table_version"] == "handover-test-1"
    assert PHONE not in json.dumps(entry.payload, ensure_ascii=False)
    assert center.incident(iid).state == state  # vẫn theo dõi tới khi đóng
    assert len(center.store.outbox) == outbox  # hệ thống không tự gửi cho nơi nhận
    assert center.ledger.verify()


def test_handover_target_must_be_in_the_approved_table(center, settings, operator):
    _write_table(settings)
    iid = _ingest(center, MEDICAL)
    n = len(center.ledger)
    with pytest.raises(ValueError, match="không có trong bảng chuyển đúng nơi"):
        center.record_handover(iid, "112", operator)
    assert len(center.ledger) == n


def test_unapproved_table_is_not_used(center, settings, operator):
    _write_table(settings, {**TABLE, "approved_by": None, "approved_on": None})
    iid = _ingest(center, MEDICAL)
    n = len(center.ledger)
    with pytest.raises(ValueError, match="chưa được duyệt"):
        center.handover_card(iid, operator)
    with pytest.raises(ValueError, match="chưa được duyệt"):
        center.record_handover(iid, "115", operator)
    assert len(center.ledger) == n


def test_missing_table_is_refused_in_vietnamese(center, operator):
    iid = _ingest(center, MEDICAL)
    with pytest.raises(ValueError, match="chưa có bảng chuyển đúng nơi"):
        center.handover_card(iid, operator)


def test_only_the_desk_hands_over(center, settings, team_lead, commander):
    _write_table(settings)
    iid = _ingest(center, MEDICAL)
    with pytest.raises(RoleDeniedError):
        center.handover_card(iid, team_lead)
    with pytest.raises(RoleDeniedError):
        center.record_handover(iid, "115", team_lead)
    assert not [e for e in center.ledger.for_incident(iid) if e.action == "HANDOVER"]
    assert center.record_handover(iid, "115", commander)["handed_over_by"] == commander.actor_id


def test_handover_api(client, settings):
    _write_table(settings)
    iid = deliver(client, MEDICAL, "zalo", sender_kind="nan_nhan")["incident_id"]
    desk = {"X-Actor-Id": "truc-xa-01", "X-Actor-Role": "truc_xa"}
    team = {"X-Actor-Id": "doi-1", "X-Actor-Role": "doi_truong"}

    assert client.get(f"/api/incidents/{iid}/handover", headers=team).status_code == 403
    card = client.get(f"/api/incidents/{iid}/handover", headers=desk)
    assert card.status_code == 200
    assert card.json()["target"] == "115"

    bad = client.post(f"/api/incidents/{iid}/handover", headers=desk, json={"target": "112"})
    assert bad.status_code == 409
    done = client.post(f"/api/incidents/{iid}/handover", headers=desk, json={"target": "115", "note": ""})
    assert done.status_code == 200
    assert done.json()["handed_over_by"] == "truc-xa-01"


# ------------------------------------------------------------------ F12 AC-F12-20 (Tiến, #103, 15/12/2026)
def test_pressing_handed_over_twice_for_the_same_target_logs_once(center, settings, clock, operator):
    """Bấm "Đã chuyển" hai lần cùng nơi nhận (bấm đúp, mạng chậm bấm lại): đúng một bản ghi; lần sau trả lại thẻ đã
    ghi, không đổi người chuyển hay thời điểm."""
    _write_table(settings)
    iid = _ingest(center, MEDICAL)
    first = center.record_handover(iid, "115", operator, note="đã gọi 115")
    clock.advance(minutes=2)
    again = center.record_handover(iid, "115", operator, note="bấm lại")
    assert again["handed_over_by"] == first["handed_over_by"]
    assert again["at"] == first["at"]
    assert len([e for e in center.ledger.for_incident(iid) if e.action == "HANDOVER"]) == 1
    # Chuyển thêm sang nơi khác là một việc khác: có bản ghi riêng.
    center.record_handover(iid, "114", operator, note="nhà sập một phần")
    assert [e.payload["target"] for e in center.ledger.for_incident(iid) if e.action == "HANDOVER"] == [
        "115",
        "114",
    ]
    assert center.ledger.verify()


def test_another_operator_sees_who_was_called_already(center, settings, clock, operator, commander):
    """Mở lại thẻ, hay người khác mở thẻ, phải thấy 115 đã được gọi lúc nào: không thì 115 nhận hai cuộc cho một ca."""
    _write_table(settings)
    iid = _ingest(center, MEDICAL)
    assert center.handover_card(iid, commander)["handed_over"] == []
    called_at = clock.t.isoformat()
    first = center.record_handover(iid, "115", operator)
    clock.advance(minutes=3)
    center.record_handover(iid, "114", commander)

    card = center.handover_card(iid, commander)
    assert [(h["target"], h["handed_over_by"]) for h in card["handed_over"]] == [
        ("115", operator.actor_id),
        ("114", commander.actor_id),
    ]
    assert card["handed_over"][0]["at"] == called_at
    assert card["handed_over"][0]["target_name_vi"] == card["targets"][0]["name_vi"]
    assert first["handed_over"] == card["handed_over"][:1]  # câu trả lời của lần bấm đã kể cả chính nó
    assert center.record_handover(iid, "115", commander)["handed_over"] == card["handed_over"]


def test_handover_keeps_the_priority(center, settings, operator):
    _write_table(settings)
    iid = _ingest(center, MEDICAL)
    before = center.incident(iid).triage
    assert before is not None
    center.record_handover(iid, "115", operator)
    after = center.incident(iid).triage
    assert after is not None
    assert (after.category, after.urgency) == (before.category, before.urgency)
    assert not [e for e in center.ledger.for_incident(iid) if e.action.startswith(("TRIAGE", "PRIORITY"))][1:]


@pytest.mark.parametrize("kind", [ActorKind.SYSTEM, ActorKind.MODEL])
def test_a_machine_cannot_record_a_handover(center, settings, kind):
    """Chỉ người bấm "Đã chuyển": hệ thống hay mô hình gọi lệnh ghi nhận, kể cả khi mang vai bàn trực, đều bị từ chối và
    chỉ có một bản ghi từ chối, không có bản ghi chuyển giao."""
    _write_table(settings)
    iid = _ingest(center, MEDICAL)
    machine = Actor(kind, "tu-dong", Role.TRUC_XA)
    with pytest.raises(RoleDeniedError):
        center.record_handover(iid, "115", machine)
    entries = center.ledger.for_incident(iid)
    assert not [e for e in entries if e.action == "HANDOVER"]
    assert len([e for e in entries if e.action == "AUTH:TU_CHOI" and e.actor_id == "tu-dong"]) == 1


def test_shipped_table_is_approved_and_lists_the_emergency_numbers():
    """Bảng ``data/reference/handover_targets.json`` được Vai A duyệt ngày 19/12/2026 nên nạp được (không bị từ chối vì
    chưa duyệt), và có đủ ba số khẩn cấp quốc gia mà thẻ chuyển giao gợi ý."""
    from cuunan.dispatch.handover import load_table

    table = load_table(Path(__file__).resolve().parents[2] / "data" / "reference" / "handover_targets.json")
    assert (table.approved_by, str(table.approved_on)) == ("vai_a", "2026-12-19")
    assert {"113", "114", "115"} <= {t.call for t in table.targets}


def test_medical_message_of_the_acceptance_criterion_with_the_shipped_table(center, settings, operator):
    """AC-F12-20 với đúng tin trong tiêu chí và bảng đang dùng: gợi ý 115, có lời dặn ca nhẹ báo trạm y tế xã; bấm "Đã
    chuyển" để lại đúng một bản ghi mang mã người bấm, mức không đổi, hộp thư đi không thêm gì."""
    shipped = Path(__file__).resolve().parents[2] / "data" / "reference" / "handover_targets.json"
    _write_table(settings, json.loads(shipped.read_text(encoding="utf-8")))
    iid = _ingest(center, "ba e kho tho lam, can xe cap cuu gap o thon 2 Hoa Thinh")
    before, outbox = center.incident(iid).triage, len(center.store.outbox)

    card = center.handover_card(iid, operator)
    assert (card["target"], card["call"]) == ("115", "115")
    [suggested] = [t for t in card["targets"] if t["target"] == card["target"]]
    assert "trạm y tế xã" in suggested["note_vi"]
    for part in (
        "Vị trí: ",
        "Hòa Thịnh",
        "Số người: ",
        "Mức: ",
        "cấp cứu y tế",
        "Bằng chứng: ",
        "Độ tin cậy: ",
    ):
        assert part in card["summary_vi"], part
    assert re.search(r"Độ tin cậy: 0,\d\d\.$", card["summary_vi"]), "số thập phân đọc theo kiểu Việt Nam"

    center.record_handover(iid, "115", operator)
    [entry] = [e for e in center.ledger.for_incident(iid) if e.action == "HANDOVER"]
    assert (entry.actor_kind, entry.actor_id) == (ActorKind.HUMAN, operator.actor_id)
    assert center.incident(iid).triage == before
    assert len(center.store.outbox) == outbox
