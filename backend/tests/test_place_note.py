"""F08 T050, F15 T037: điểm trên bản đồ là tâm xã hay điểm của thôn thì bàn trực, đội và bàn 113 mô phỏng đều thấy đúng như vậy.

Tin nêu "thôn 2 xã Hòa Thịnh" có nhãn cấp thôn, nhưng danh bạ chưa có điểm của thôn 2 nên tọa độ là tâm xã, sai số bảy cây số.
Trước đây thẻ gửi đội chỉ ghi tọa độ kèm Plus Code, không nói sai số và không nêu tên thôn.
"""

from __future__ import annotations

import shutil

import pytest

from cuunan.cards.builder import update_card
from cuunan.cards.channel import card_message
from cuunan.config import Settings
from cuunan.dispatch.handover import summary_vi
from cuunan.domain.enums import Channel, LocationResolution, SenderKind
from cuunan.domain.models import Location
from cuunan.geo.admin import AdminResolver
from cuunan.geo.locate import locate
from cuunan.geo.place_note import place_note_vi
from cuunan.interop.handoff import build_body
from cuunan.interop.models import HandoffKind
from cuunan.service import PlanDecision
from cuunan.service.center import CommandCenter
from cuunan.service.views import incident_view

NUMBERED = "Cứu với, nước lên tới mái rồi, nhà ở thôn 2 xã Hòa Thịnh huyện Tây Hòa, có bà 85 tuổi nằm liệt"
ON_THE_MAP = "Cứu với, nước lên tới mái rồi, nhà ở thôn Mỹ Điền xã Hòa Thịnh, có bà 85 tuổi nằm liệt"
COMMUNE_ONLY = "Cứu với, nước lên tới mái rồi, nhà ở xã Hòa Thịnh, có bà 85 tuổi nằm liệt"


@pytest.fixture(scope="module")
def resolver() -> AdminResolver:
    return AdminResolver.for_area(Settings(_env_file=None))


@pytest.mark.parametrize(
    ("text", "hamlet", "centre", "says"),
    [
        (NUMBERED, "thôn 2", True, "tâm xã Hòa Thịnh, sai số khoảng 7 km"),
        (COMMUNE_ONLY, None, True, "tâm xã Hòa Thịnh"),
        ("nước lên, nhà số 12 đường Hùng Vương, khu phố 4, xã Hòa Thịnh", "khu phố 4", True, "tâm xã"),
    ],
)
def test_a_point_at_the_commune_centre_is_called_that(resolver, text, hamlet, centre, says):
    loc = locate(text, resolver)
    assert (loc.hamlet_vi, loc.commune_centre) == (hamlet, centre)
    note = place_note_vi(loc)
    assert note is not None
    assert says in note
    assert "không phải chỗ người gặp nạn" in note
    assert ("Tin nêu: " in note) is (hamlet is not None)


def test_a_hamlet_found_on_the_map_is_not_called_the_commune_centre(resolver):
    if resolver.area.hamlets is None:
        pytest.skip("không có danh bạ thôn")
    loc = locate(ON_THE_MAP, resolver)
    assert (loc.resolution, loc.commune_centre) == (LocationResolution.THON_TO, False)
    note = place_note_vi(loc)
    assert note is not None
    assert "Mỹ Điền" in note
    assert "khoảng 2 km" in note
    assert "tâm xã" not in note


def test_a_measured_point_needs_no_note(resolver):
    loc = locate("cứu với, tôi ở 12.8801, 109.2612", resolver)
    assert loc.resolution == LocationResolution.TOA_DO
    assert place_note_vi(loc) is None
    assert place_note_vi(Location()) is None


def _assigned(center, commander, text: str) -> str:
    iid = center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    return iid


def test_the_team_reads_what_the_point_is_and_which_hamlet_was_named(center, commander):
    iid = _assigned(center, commander, NUMBERED)
    (card,) = center.store.cards.values()
    text = card_message(card)
    assert "LƯU Ý: Điểm này là tâm xã Hòa Thịnh" in text
    assert "Tin nêu: thôn 2." in text
    shown = incident_view(center.incident(iid))["location"]
    assert (shown["hamlet"], shown["commune_centre"]) == ("thôn 2", True)
    assert shown["place_note_vi"] == card.place_note_vi


def test_only_the_desk_and_the_team_sent_there_read_the_hamlet(center, commander):
    """Tên thôn là lời của người gửi: trước khi giao đội, người ngoài bàn trực chỉ biết điểm đó là tâm xã."""
    iid = center.ingest(NUMBERED, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    outside = center.incident_detail(iid, show_text=False)["location"]
    (row,) = (r["location"] for r in center.queue() if r["incident_id"] == iid)
    for loc in (outside, row):
        assert (loc["hamlet"], loc["commune_centre"]) == (None, True)
        assert loc["place_note_vi"].startswith("Điểm này là tâm xã Hòa Thịnh")
        assert "thôn 2" not in loc["place_note_vi"]
    assert center.incident_detail(iid)["location"]["hamlet"] == "thôn 2"
    assert "thôn 2" in center.incident_detail(iid)["location"]["place_note_vi"]
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[iid]), commander)
    assert center.incident_detail(iid, show_text=False)["location"]["hamlet"] == "thôn 2"


def test_a_pin_from_the_desk_takes_the_note_off_the_card(center, commander, operator):
    iid = _assigned(center, commander, NUMBERED)
    (before,) = center.store.cards.values()
    center.set_location(iid, 12.8801, 109.2612, operator, "ghim theo lời gọi lại")
    (after,) = center.store.cards.values()
    assert after.version == before.version + 1
    assert after.place_note_vi is None
    assert "LƯU Ý" not in card_message(after)


def test_naming_the_hamlet_later_sends_the_card_again(center, commander):
    """Điểm vẫn là tâm xã, chỉ có thêm tên thôn: đội phải nhận bản mới vì đó là thứ để hỏi đường."""
    iid = _assigned(center, commander, COMMUNE_ONLY)
    (card,) = center.store.cards.values()
    inc = center.incident(iid)
    told = inc.model_copy(update={"location": inc.location.model_copy(update={"hamlet_vi": "thôn 3"})})
    again = update_card(card, told, center.now())
    assert (again.version, again.changed_fields) == (card.version + 1, ["place_note_vi"])
    assert "Tin nêu: thôn 3." in card_message(again)


def test_the_partner_desk_is_told_the_commune_only(center):
    iid = center.ingest(NUMBERED, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    inc = center.incident(iid)
    assert inc.location.resolution == LocationResolution.THON_TO
    place = build_body(inc, HandoffKind.GAY_ROI).location
    assert place is not None
    assert place.resolution == LocationResolution.XA


NAMED = "Nhà số 8 thôn Mỹ Điền xã Hòa Thịnh, nước ngập tới ngực, 4 người, cứu với, gọi 0900000121"
HOUSE = "Nhà số 8 xã Hòa Thịnh, nước tới ngực, nhà 4 người, cứu với, gọi 0900000121"


@pytest.mark.parametrize("texts", [(NAMED, HOUSE), (HOUSE, NAMED)], ids=["thon truoc", "so nha truoc"])
def test_a_merged_ticket_keeps_the_point_nearest_the_house(settings, clock, texts):
    """Tin ghi số nhà có nhãn mịn hơn, nhưng tọa độ của nó là tâm xã: gộp vào không được kéo điểm rời khỏi thôn."""
    hamlets = settings.reference_file("thon.csv")
    hamlets.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(Settings(_env_file=None).reference_file("thon.csv"), hamlets)
    center = CommandCenter(settings, use_configured_client=False, clock=clock)
    for text in texts:
        iid = center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    inc = center.incident(iid)
    assert len(inc.requests) == 2
    assert (inc.location.hamlet_vi, inc.location.commune_centre) == ("thôn Mỹ Điền", False)
    assert inc.location.uncertainty_m == 2_000


def test_the_words_read_to_a_call_centre_say_the_point_is_not_the_house(center):
    """Người trực đọc đoạn này cho 113, 114, 115: nêu tọa độ mà không nói đó là tâm xã thì xe tới sai chỗ."""
    iid = center.ingest(NUMBERED, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    read_out = summary_vi(center.incident(iid))
    assert "LƯU Ý: Điểm này là tâm xã Hòa Thịnh" in read_out
    assert "Tin nêu: thôn 2. Số người:" in read_out


def test_the_reason_does_not_claim_the_hamlet_was_found(center):
    iid = center.ingest(NUMBERED, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    reason = center.incident(iid).triage.rationale_vi
    assert "Tin có tên thôn nhưng điểm trên bản đồ mới là tâm xã" in reason
    assert "Vị trí mới ở cấp thôn" not in reason
