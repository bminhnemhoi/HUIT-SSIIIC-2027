from datetime import timedelta

from cuunan.domain.enums import Channel, Hazard, LocationResolution, ResultSource, Vulnerable
from cuunan.domain.models import ExtractedRequest, Location
from cuunan.fusion import Deduplicator, household_keys, merge_into, new_incident
from cuunan.fusion.dedup import FlagKind, MatchKind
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


# --- F09 T012 (R3, issue #13 mục 6.2): cùng số liên lạc tự nó không phải lý do gộp. Tình nguyện viên và người thân dùng
# một số báo cho nhiều nhà; chỉ gộp khi có bằng chứng dương là cùng hộ hoặc gần nhau, hoặc khi là tin cập nhật và số
# đó chỉ có đúng một sự vụ đang mở. Còn lại: sự vụ mới kèm cờ CUNG_SO_KHAC_HO để người trực xem.
SAME = "pii://contact/x"


def _incident(rid, text, d, **kw):
    inc = new_incident(_req(rid, contact=SAME, **kw))
    d.remember(inc.incident_id, text)
    return inc


def test_same_contact_different_commune_flagged_not_merged():
    d = _dedup()
    inc = _incident("a", "Nhà bà H. ở thôn Mỹ Xuân nước lên", d)
    req, text = _req("b", contact=SAME, commune="22015"), "nha ba H thon My Xuan nuoc len"
    decision = d.decide(req, text, [inc])
    assert decision.kind == MatchKind.CO
    assert [(c.incident_id, c.kind) for c in decision.candidates] == [
        (inc.incident_id, FlagKind.CUNG_SO_KHAC_HO)
    ]
    assert d.best_match(req, text, [inc]) is None


def test_same_contact_different_household_flagged():
    d = _dedup()
    inc = _incident("a", "Nhà bà H. ở thôn Mỹ Xuân nước lên", d)
    req, text = _req("b", contact=SAME), "nha ong T. o thon Phuoc My cung bi ngap, cuu voi"
    decision = d.decide(req, text, [inc])
    assert decision.kind == MatchKind.CO
    assert decision.candidates[0].kind == FlagKind.CUNG_SO_KHAC_HO
    assert any("cùng số liên lạc" in r for r in decision.candidates[0].reasons)
    assert d.best_match(req, text, [inc]) is None


def test_same_contact_no_shared_key_flagged():
    """Cùng số, cùng xã, tin trước chỉ nêu bà H., tin sau chỉ nêu thôn Phước Mỹ: không chung khóa nào thì không gộp."""
    d = _dedup()
    inc = _incident("a", "Nhà bà H. bị ngập, cứu với", d)
    req, text = _req("b", contact=SAME), "thon Phuoc My nuoc len nhanh, co nguoi gia"
    decision = d.decide(req, text, [inc])
    assert decision.kind == MatchKind.CO
    assert d.best_match(req, text, [inc]) is None


def test_same_contact_same_household_merges():
    d = _dedup()
    inc = _incident("a", "Nhà bà H. ở thôn Mỹ Xuân nước lên tới mái", d)
    req, text = _req("b", contact=SAME), "nuoc dang rut roi nhung ca nha van con ket tren mai o thon My Xuan"
    m = d.best_match(req, text, [inc])
    assert m is not None
    assert m.incident_id == inc.incident_id
    assert any("cùng số liên lạc" in r for r in m.reasons)
    assert any("thon my xuan" in r for r in m.reasons)


def test_same_contact_close_precise_points_merge():
    d = _dedup()
    inc = _incident("a", "o day nuoc len", d, lat=12.8900, lon=109.2500)
    req = _req("b", contact=SAME, lat=12.8910, lon=109.2505)
    m = d.best_match(req, "van chua ai toi", [inc])
    assert m is not None
    assert any("cách nhau" in r for r in m.reasons)


def test_same_contact_update_merges_single_open():
    d = _dedup()
    inc = _incident("a", "Nhà bà H. ở thôn Mỹ Xuân nước lên", d)
    req, text = _req("b", contact=SAME, at=T0 + timedelta(minutes=30)), "nuoc len toi mai roi, cuu voi"
    m = d.best_match(req, text, [inc])
    assert m is not None
    assert m.incident_id == inc.incident_id


def test_same_contact_two_open_incidents_flags_all():
    """Tình nguyện viên đã báo hai hộ bằng một số; tin cập nhật không nêu hộ nào thì gắn cờ cả hai, không đoán."""
    d = _dedup()
    a = _incident("a", "Nhà bà H. ở thôn Mỹ Xuân nước lên", d)
    b = _incident("b", "Nhà ông T. ở thôn Phước Mỹ có người già", d)
    req, text = _req("c", contact=SAME), "nuoc len toi mai roi, cuu voi"
    decision = d.decide(req, text, [a, b])
    assert decision.kind == MatchKind.CO
    assert {c.incident_id for c in decision.candidates} == {a.incident_id, b.incident_id}
    assert all(c.kind == FlagKind.CUNG_SO_KHAC_HO for c in decision.candidates)
    assert d.best_match(req, text, [a, b]) is None


def test_same_contact_ignores_closed_incident():
    from cuunan.domain.enums import IncidentState

    d = _dedup()
    closed = _incident("a", "Nhà bà H. ở thôn Mỹ Xuân nước lên", d)
    closed.state = IncidentState.RESOLVED
    decision = d.decide(_req("b", contact=SAME), "nuoc len toi mai roi", [closed])
    assert decision.kind == MatchKind.MOI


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


# --- F09 T009 (AC-F09-02, AC-F09-08, AC-F09-09, research R2): không gộp nhầm hai hộ khác nhau.
ONG_T = "Nhà ông T. ở thôn Mỹ Xuân, Hòa Thịnh nước lên tới nóc rồi, có 4 người"
ANH_K = "Nhà anh K. thôn Mỹ Xuân Hòa Thịnh nước lên tới nóc rồi, 4 người"


def _seen(d, rid, text, **kw):
    inc = new_incident(_req(rid, **kw))
    d.remember(inc.incident_id, text)
    return inc


def test_two_households_same_hamlet_not_merged():
    d = _dedup()
    first = _seen(d, "a", ONG_T, contact="pii://contact/t", people=4)
    req = _req("b", contact="pii://contact/k", people=4, at=T0 + timedelta(minutes=30))
    assert d.best_match(req, ANH_K, [first]) is None


def test_two_named_people_same_hamlet_flagged_not_merged():
    d = _dedup()
    first = _seen(d, "a", ONG_T, contact="pii://contact/t", people=4)
    req = _req("b", contact="pii://contact/k", people=4, at=T0 + timedelta(minutes=30))
    decision = d.decide(req, ANH_K, [first])
    assert decision.kind == MatchKind.CO
    [flag] = decision.candidates
    assert flag.incident_id == first.incident_id
    assert flag.kind == FlagKind.KHAC_NGUOI
    assert any("ong t" in r and "anh k" in r for r in flag.reasons)


def test_different_hamlets_same_commune_never_merge():
    d = _dedup()
    a = "Nhà tôi ở thôn Phú Thứ xã Hòa Thịnh nước lên tới nóc rồi, có 4 người"
    b = "Nhà tôi ở thôn Phước Mỹ xã Hòa Thịnh nước lên tới nóc rồi, có 4 người"
    first = _seen(d, "a", a, people=4)
    decision = d.decide(_req("b", people=4), b, [first])
    assert decision.kind == MatchKind.MOI  # hai thôn khác tên là hai nơi: không gộp, không cờ
    numbered = _seen(d, "c", "thon 3 nuoc len toi noc roi co 4 nguoi", people=4)
    assert (
        d.decide(_req("d", people=4), "thon 5 nuoc len toi noc roi co 4 nguoi", [numbered]).kind
        == MatchKind.MOI
    )


def test_hamlet_prefix_variants_still_match():
    d = _dedup()
    first = _seen(
        d, "a", "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh, có bà 85 tuổi nằm liệt"
    )
    req = _req("b", at=T0 + timedelta(minutes=20))
    m = d.best_match(
        req, "Nha ba ngoai em o thon My Xuan, Hoa Thinh dang ket tren mai, ba 85 tuoi liet", [first]
    )
    assert m is not None
    assert any("thon my xuan" in r for r in m.reasons)


# --- F09 T016 (data-model mục 2): ba loại quyết định, ngưỡng cờ dưới ngưỡng gộp.
def test_borderline_score_is_flagged_not_merged():
    d = Deduplicator(radius_m=800, window_min=180, threshold=0.9, flag_threshold=0.35)
    first = _seen(d, "a", ONG_T, people=4)
    decision = d.decide(_req("b"), "thon My Xuan bi ngap, cho xin ca no", [first])
    assert decision.kind == MatchKind.CO
    assert decision.candidates[0].kind == FlagKind.VUNG_BIEN
    assert 0.35 <= decision.candidates[0].score < 0.9


def test_low_score_is_new_without_flag():
    d = _dedup()
    first = _seen(d, "a", "sat lo dat sau nha", commune="22276")
    assert d.decide(_req("b"), "het do an hai ngay roi", [first]).kind == MatchKind.MOI


def test_flag_threshold_must_be_below_merge_threshold():
    import pytest

    with pytest.raises(ValueError, match="ngưỡng"):
        Deduplicator(radius_m=800, window_min=180, threshold=0.4, flag_threshold=0.5)


# --- F08 T015 (AC-F08-19): ở GĐ0 tọa độ của độ phân giải so_nha là tâm xã, không phải điểm thật; hai tin cùng tâm xã
# không được tính "cách nhau 0 m". Kịch bản gốc (thôn Mỹ Xuân, thôn Phú Thứ) nay bị chặn cứng vì khác thôn (F09 T011), nên
# kiểm thêm cặp không nêu thôn, và cặp cùng số liên lạc (luật R3 cũng không được lấy khoảng cách tâm xã làm bằng chứng).
def _house(rid, contact):
    req = _req(rid, contact=contact)
    return req.model_copy(
        update={"location": req.location.model_copy(update={"resolution": LocationResolution.SO_NHA})}
    )


def test_centroid_house_numbers_not_near():
    d = _dedup()
    first = new_incident(_house("a", "pii://contact/1"))
    d.remember(first.incident_id, "so nha 12 thon My Xuan bi ngap")
    assert d.best_match(_house("b", "pii://contact/2"), "so nha 40 thon Phu Thu bi ngap", [first]) is None
    d.remember(first.incident_id, "so nha 12 bi ngap")
    m = d._score(_house("c", "pii://contact/3"), "so nha 40 bi ngap", first)
    assert m is not None
    assert not any("cách nhau" in r for r in m.reasons)


def test_same_contact_centroid_house_numbers_are_not_proximity_evidence():
    d = _dedup()
    first = new_incident(_house("a", SAME))
    d.remember(first.incident_id, "Nhà bà H. số nhà 12 bị ngập")
    decision = d.decide(_house("b", SAME), "so nha 40 thon Phuoc My nuoc len", [first])
    assert decision.kind == MatchKind.CO
    assert decision.candidates[0].kind == FlagKind.CUNG_SO_KHAC_HO
