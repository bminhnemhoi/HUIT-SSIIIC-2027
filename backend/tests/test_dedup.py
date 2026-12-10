from datetime import timedelta

import pytest

from cuunan.domain.enums import Channel, Hazard, LocationResolution, ResultSource, Vulnerable
from cuunan.domain.models import ExtractedRequest, Location
from cuunan.fusion import Deduplicator, household_keys, merge_into, new_incident
from tests.conftest import T0


def _req(rid, commune="22276", contact=None, people=None, vulnerable=(), at=T0, lat=None, lon=None):
    res = LocationResolution.TOA_DO if lat else LocationResolution.XA
    loc = Location(
        lat=lat or 12.89,
        lon=lon or 109.25,
        commune_code=commune,
        commune_name="X",
        resolution=res,
        confidence=0.6,
    )
    return ExtractedRequest(
        report_id=rid,
        channel=Channel.ZALO,
        received_at=at,
        hazards=[Hazard.NUOC_DANG],
        location=loc,
        contact_ref=contact,
        people_count=people,
        vulnerable=list(vulnerable),
        extraction_confidence=0.6,
        source=ResultSource.RULES,
        model_version="t",
    )


def _dedup():
    return Deduplicator(radius_m=800, window_min=180, threshold=0.45)


def test_household_keys():
    keys = household_keys("Nhà bà H. 85 tuổi ở thôn Mỹ Xuân, gần chợ, bị ngập")
    assert {"thon:thon my xuan", "nguoi:ba h", "tuoi:85", "moc:cho"} <= keys


def test_household_keys_variants_and_no_junk():
    assert "thon:khu pho 4" in household_keys("Vo con toi o KP4 Hoa Hiep Trung")
    assert "thon:khu pho 4" in household_keys("Khu phố 4 Hòa Hiệp Trung")
    assert "thon:thon my xuan" in household_keys("cuu nha ba H thon my xuan voi")  # tin không dấu
    junk = household_keys("chạy qua nhà hàng xóm ko kịp, đội nào trực, tổ quá nước")
    assert not any(k.startswith("thon:") for k in junk)
    assert "than:ong ba ngoai" in household_keys("Ông bà ngoại tui 2 người")


def test_same_contact_merges_when_the_commune_agrees_or_is_unknown():
    d = _dedup()
    inc = new_incident(_req("a", contact="pii://contact/x"))
    d.remember(inc.incident_id, "nuoc len")
    for commune in (
        "22276",
        None,
    ):  # tin sau cùng xã, hoặc chưa nêu xã ("thôn Mỹ Xuân" gửi sau, tọa độ ngoài tỉnh)
        m = d.best_match(_req("b", contact="pii://contact/x", commune=commune), "hoan toan khac", [inc])
        assert m is not None
        assert m.score == 1.0


def test_same_contact_reporting_another_commune_is_a_separate_incident():
    """Dò thử Q15: một SĐT báo hộ mình ở Hòa Thịnh rồi báo nhà bác ở Sơn Thành bị sạt lở: hai sự vụ."""
    d = _dedup()
    inc = new_incident(_req("a", contact="pii://contact/x"))
    d.remember(inc.incident_id, "nuoc len")
    assert (
        d.best_match(_req("b", contact="pii://contact/x", commune="22180"), "sat lo vui 2 nguoi", [inc])
        is None
    )


def test_short_identical_texts_from_different_senders_do_not_merge():
    """Dò thử Q13: hai người cùng nhắn "cứu với", không vị trí: chỉ giống chữ, không có dấu hiệu cùng hộ."""
    d = _dedup()
    for text in ("cứu với", "[SĐT]", "SOS help"):
        inc = new_incident(_req("a", commune=None, contact="pii://contact/1"))
        d.remember(inc.incident_id, text)
        assert d.best_match(_req("b", commune=None, contact="pii://contact/2"), text, [inc]) is None


def test_named_heads_of_different_households_do_not_merge():
    """Dò thử Q9: cùng thôn Mỹ Xuân, cùng xã, nhưng nhà ông Tư và nhà bà Năm là hai hộ."""
    d = _dedup()
    inc = new_incident(_req("a", contact="pii://contact/1"))
    d.remember(inc.incident_id, "Nhà ông Tư thôn Mỹ Xuân xã Hòa Thịnh, 3 người kẹt trên mái, nước lên")
    other = "Nhà bà Năm thôn Mỹ Xuân xã Hòa Thịnh, có em bé 1 tháng tuổi, nước vào nhà"
    assert d.best_match(_req("b", contact="pii://contact/2"), other, [inc]) is None


def test_matching_or_initialled_names_still_merge():
    d = _dedup()
    inc = new_incident(_req("a", contact="pii://contact/1"))
    d.remember(
        inc.incident_id, "Nhà ông Nguyễn Văn Tư thôn Mỹ Xuân xã Hòa Thịnh, 3 người kẹt trên mái, nước lên"
    )
    for text in (
        "Nhà bà Tư thôn Mỹ Xuân xã Hòa Thịnh, 3 người kẹt trên mái",  # vợ ông Tư: cùng hộ
        "Cứu nhà ông T. thôn Mỹ Xuân xã Hòa Thịnh, 3 người kẹt trên mái",
    ):
        assert d.best_match(_req("b", contact="pii://contact/2"), text, [inc]) is not None


def test_city_name_is_not_a_hamlet_key():
    """Dò thử Q10: "Buôn Ma Thuột" là tên thành phố cũ, không phải tên buôn."""
    text = "Phường Tân Lập, Buôn Ma Thuột: nhà tôi 4 người kẹt trên mái, nước lên"
    assert "thon:buon ma thuot" in household_keys(text)
    assert not any(k.startswith("thon:") for k in household_keys(text, frozenset({"buon ma thuot"})))
    assert "thon:buon dong" in household_keys("ở Buôn Đông, xã Ea Tul", frozenset({"buon ma thuot"}))


def test_different_commune_never_merges():
    d = _dedup()
    inc = new_incident(_req("a"))
    text = "nha ba H. thon My Xuan nuoc len co 5 nguoi"
    d.remember(inc.incident_id, text)
    assert d.best_match(_req("b", commune="22015"), text, [inc]) is None


def test_relatives_reporting_same_household_merge():
    d = _dedup()
    inc = new_incident(_req("a", people=5, vulnerable=[Vulnerable.NGUOI_GIA]))
    d.remember(inc.incident_id, "Nhà bà H. ở thôn Mỹ Xuân, Hòa Thịnh nước lên tới mái, 5 người, bà 85 tuổi")
    m = d.best_match(
        _req("b", people=5, vulnerable=[Vulnerable.NGUOI_GIA], at=T0 + timedelta(minutes=40)),
        "cuu nha ba H thon my xuan hoa thinh voi, ba gia 85 tuoi",
        [inc],
    )
    assert m is not None
    assert any("thon my xuan" in r for r in m.reasons)


def test_far_apart_precise_points_do_not_merge():
    d = _dedup()
    inc = new_incident(_req("a", lat=12.89, lon=109.25))
    d.remember(inc.incident_id, "thon my xuan")
    assert d.best_match(_req("b", lat=12.95, lon=109.25), "thon my xuan", [inc]) is None


def test_merge_keeps_best_location_and_union_of_groups():
    inc = new_incident(_req("a", vulnerable=[Vulnerable.NGUOI_GIA], people=3))
    merge_into(
        inc,
        _req("b", vulnerable=[Vulnerable.TRE_SO_SINH], people=5, lat=12.891, lon=109.251, contact="c"),
        T0 + timedelta(minutes=5),
    )
    assert inc.location.resolution == LocationResolution.TOA_DO
    assert inc.people_count == 5
    assert set(inc.vulnerable) == {Vulnerable.NGUOI_GIA, Vulnerable.TRE_SO_SINH}
    assert inc.independent_sources == 2


# ------------------------------------------------------------------ qua cả đường tiếp nhận (dò thử 10/12/2026)

ROOF_HOA_THINH = "Nhà tôi thôn Mỹ Xuân xã Hòa Thịnh, 3 người kẹt trên mái, nước lên"


def test_junk_phone_field_is_not_a_shared_contact(center):
    """Dò thử Q14: ô SĐT ghi "không có" ở cả hai tin từng gộp vụ sạt lở Sơn Thành vào sự vụ Hòa Thịnh."""
    a = center.ingest(ROOF_HOA_THINH, Channel.WEB, phone="không có")
    b = center.ingest(
        "Sạt lở đất vùi lấp nhà ở thôn 1 xã Sơn Thành, có 2 người bên trong", Channel.WEB, phone="không có"
    )
    assert not b.merged
    assert b.incident_id != a.incident_id
    assert (
        center.incident(b.incident_id).location.commune_name
        != center.incident(a.incident_id).location.commune_name
    )
    assert center.store.messages[b.msg_id].contact_ref is None
    assert len(center.vault) == 0


@pytest.mark.parametrize("phone", ["0084 900 000 123", "+84 900 000 124", "+44 20 7946 0000"])
def test_phone_field_in_international_form_is_kept(center, phone):
    """Số gõ dạng 0084 hoặc số nước ngoài từng bị bỏ im lặng: P1 mà đội không gọi lại được."""
    r = center.ingest(ROOF_HOA_THINH, Channel.WEB, phone=phone)
    assert center.store.messages[r.msg_id].contact_ref is not None
    assert len(center.vault) == 1


def test_valid_phone_reporting_two_communes_makes_two_incidents(center):
    a = center.ingest(ROOF_HOA_THINH, Channel.WEB, phone="0900000220")
    b = center.ingest(
        "Báo giúp nhà bác tôi ở thôn 1 xã Sơn Thành bị sạt lở vùi 2 người", Channel.WEB, phone="0900000220"
    )
    assert not b.merged
    assert b.priority == "P1"
    assert (
        center.incident(b.incident_id).location.commune_name
        != center.incident(a.incident_id).location.commune_name
    )
    c = center.ingest("thôn Mỹ Xuân, xã Hòa Thịnh, vẫn còn kẹt", Channel.WEB, phone="0900000220")
    assert c.merged  # cùng số, cùng xã: vẫn là một sự vụ
    assert c.incident_id == a.incident_id


def test_two_people_typing_cuu_voi_get_two_incidents(center):
    a = center.ingest("cứu với", Channel.WEB, phone="0900000221")
    b = center.ingest("cứu với", Channel.WEB, phone="0900000222")
    assert not b.merged
    assert b.incident_id != a.incident_id
    assert b.ticket_code != a.ticket_code


def test_two_households_in_buon_ma_thuot_stay_apart(center):
    center.ingest(
        "Phường Tân Lập, Buôn Ma Thuột: nhà tôi 4 người kẹt trên mái, nước lên",
        Channel.WEB,
        phone="0900000213",
    )
    b = center.ingest(
        "Phường Tân Lập, Buôn Ma Thuột: cụ ông 90 tuổi nằm liệt, nước vào nhà",
        Channel.WEB,
        phone="0900000214",
    )
    assert not b.merged
