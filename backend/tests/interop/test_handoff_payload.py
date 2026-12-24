"""F36 T074, T081, bản cắt gọn (AC-F36-04, 21, 27): đúng những byte rời bàn trực, với MỌI sự vụ của kịch bản S1.

Danh sách trường và các tập giá trị ở đây chép tay từ quyết định phạm vi ngày 24/12/2026. Mọi chữ trong thẻ phải thuộc một
tập đóng (mã sự vụ, loại việc, mức, độ phân giải vị trí, tên xã trong bảng địa danh, giờ), nên câu của người báo, tên người,
số điện thoại và mã phiếu không có chỗ nào để lọt vào, kể cả khi viết theo cách bộ che không nhận ra.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

import pytest

from cuunan.domain.enums import ActorKind, Hazard, LocationResolution, Priority, Role
from cuunan.domain.state_machine import Actor
from cuunan.geo.communes import commune_catalog
from cuunan.interop.handoff import build_body
from cuunan.interop.models import HandoffKind
from cuunan.interop.sim import canonical
from cuunan.policy.pii_patterns import has_phone_or_email
from cuunan.replay.scenario import list_scenarios, load_scenario, settings_for
from cuunan.service import CommandCenter
from tests.interop.conftest import desk_of
from tests.test_households_s1_replay import DATA, S1

CMD = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)
TRUC = Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)
TOP = {
    "incident_id",
    "security_kind",
    "priority",
    "people_count",
    "location",
    "commune_name",
    "first_report_at",
}
PLACE = {"lat", "lon", "resolution", "uncertainty_m"}
KINDS = ("trom_cuop", "gay_roi", "danh_nhau", "mat_tich_nghi_bi_hai")
PRIORITIES = {None, *(p.value for p in Priority)}
RESOLUTIONS = {r.value for r in LocationResolution}
# Khóa được có trong nhật ký INTEROP:*; không vị trí, không xã, không mức, không câu chữ
LEDGER_KEYS = {
    "handoff_id",
    "partner_id",
    "simulated",
    "card_version",
    "kind",
    "field_names",
    "includes_contact",
    "action_id",
    "policy",
    "policy_version",
    "attempt",
    "attempts",
    "outcome",
    "error",
    "last_error",
    "acceptance_code",
    "status",
    "partner_at",
}


def _spy(center: CommandCenter, monkeypatch: pytest.MonkeyPatch) -> list[bytes]:
    """Mọi gói tới bàn 113 mô phỏng, đúng byte bàn đó nhận."""
    desk, sent = desk_of(center), []
    deliver = desk.deliver

    def record(key: str, raw: bytes, sha256: str, now: datetime) -> Any:
        sent.append(raw)
        return deliver(key, raw, sha256, now)

    monkeypatch.setattr(desk, "deliver", record)
    return sent


def _check_packet(raw: bytes, communes: set[str]) -> dict[str, Any]:
    body = json.loads(raw)
    assert set(body) == TOP
    assert re.fullmatch(r"inc-[0-9a-f]{10}", body["incident_id"])
    assert body["security_kind"] in KINDS
    assert body["priority"] in PRIORITIES
    assert body["people_count"] is None or type(body["people_count"]) is int
    assert body["commune_name"] is None or body["commune_name"] in communes
    assert datetime.fromisoformat(body["first_report_at"]).tzinfo is not None
    if (place := body["location"]) is not None:
        assert set(place) == PLACE
        assert place["resolution"] in RESOLUTIONS
        assert all(isinstance(place[k], float) for k in ("lat", "lon"))
        assert place["uncertainty_m"] is None or isinstance(place["uncertainty_m"], (int, float))
    return body


def _check_ledger(center: CommandCenter, secrets: list[str]) -> int:
    entries = [e for e in center.ledger if e.action.startswith("INTEROP:")]
    for e in entries:
        assert set(e.payload) <= LEDGER_KEYS, e.action
        assert e.payload["simulated"] is True, e.action
        text = json.dumps(e.payload, ensure_ascii=False)
        assert not [s for s in secrets if s in text], e.action
    return len(entries)


@pytest.mark.skipif(S1 not in list_scenarios(DATA), reason="chưa có S1")
def test_every_s1_incident_sends_only_the_allowed_fields(settings, monkeypatch):
    scenario = load_scenario(DATA, S1)
    now = [scenario.base_time]
    s = settings_for(settings.model_copy(update={"data_dir": DATA, "scenario": S1}), scenario)
    center = CommandCenter(s, use_configured_client=False, clock=lambda: now[0])
    for m in scenario.messages:
        now[0] = scenario.at(m)
        center.ingest(m.text, m.channel, now[0], sender_kind=m.sender_kind, source_ref=m.msg_id)
    sent = _spy(center, monkeypatch)
    communes = {c.name for c in commune_catalog(center.resolver)}
    incidents = list(center.store.incidents.values())
    for inc in incidents:  # cả sự vụ không gửi được: thân thẻ dựng từ sự vụ nào cũng chỉ có bảy trường
        for kind in KINDS:
            _check_packet(canonical(build_body(inc, HandoffKind(kind))), communes)
    # Sự vụ đang mở mà gửi được: mọi sự vụ trừ sự vụ có người cần cấp cứu (hệ thống bảo gọi 115)
    medical = [i.incident_id for i in incidents if Hazard.CAP_CUU_Y_TE in i.hazards]
    ready = [i for i in incidents if i.incident_id not in medical and i.merged_into is None]
    for n, inc in enumerate(ready):
        card = center.interop.propose(inc.incident_id, HandoffKind(KINDS[n % 4]), TRUC)[0]
        assert card.action_id is not None
        center.decide_pending(card.action_id, True, "đã gọi 113", CMD)
        center.interop.pump()
    assert len(sent) == len(ready) > 0
    assert {json.loads(raw)["incident_id"] for raw in sent} == {i.incident_id for i in ready}
    tickets = [i.ticket_code for i in incidents if i.ticket_code]
    assert tickets
    for raw, inc in zip(sent, ready, strict=True):
        body = _check_packet(raw, communes)
        text = raw.decode()
        assert not [t for t in tickets if t in text]
        assert not has_phone_or_email(json.dumps({k: v for k, v in body.items() if k != "first_report_at"}))
        assert inc.location.raw_text not in text or not inc.location.raw_text
    for iid in medical:
        assert center.interop.preview(iid, HandoffKind.TROM_CUOP, TRUC).call == "115"
    names = sorted({json.loads(raw)["commune_name"] for raw in sent if json.loads(raw)["commune_name"]})
    logged = _check_ledger(center, [*tickets, *names])
    print(
        f"\nS1: {len(scenario.messages)} tin, {len(incidents)} sự vụ, {len(sent)} thẻ đã gửi, "
        f"{len(medical)} sự vụ được bảo gọi 115, {logged} bản ghi INTEROP:*"
    )
    assert center.ledger.verify()


def test_planted_personal_data_never_leaves(center, report, operator, commander, monkeypatch):
    """Tin có đủ thứ không được gửi: số viết tách, số đọc thành chữ, tên, thư điện tử, câu kể riêng."""
    planted = (
        "0900000456",
        "0900 000 457",
        "Tuấn",
        "bà Lan",
        "tuan@vi-du.vn",
        "cây khế",
        "không chín không không",
    )
    text = (
        "Kẻ trộm phá cửa nhà bà Lan cạnh cây khế ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, em tên Tuấn, gọi "
        "0900000456 hoặc 0900 000 457, thư tuan@vi-du.vn, không chín không không không không không bốn năm sáu"
    )
    incident_id = report(center, text, "0900000456")
    sent = _spy(center, monkeypatch)
    card = center.interop.propose(incident_id, HandoffKind.TROM_CUOP, operator)[0]
    center.decide_pending(card.action_id, True, "đã gọi 113", commander)
    center.interop.pump()
    (raw,) = sent
    _check_packet(raw, {c.name for c in commune_catalog(center.resolver)})
    ticket = center.incident(incident_id).ticket_code
    kept = [p for p in (*planted, ticket) if p in raw.decode()]
    assert kept == []
    _check_ledger(center, [*planted, ticket, "Hòa Thịnh"])
    # Hàng chờ duyệt, sự kiện của màn hình và sổ của bàn mô phỏng cũng không có
    shown = json.dumps(
        [p.action.payload for p in center.pending_actions()]
        + [e.data for e in center.store.events_since(0) if e.kind.startswith("handoff.")]
        + [e.model_dump(mode="json") for e in desk_of(center).book.values()],
        ensure_ascii=False,
    )
    assert [p for p in (*planted, ticket) if p in shown] == []
