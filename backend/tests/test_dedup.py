import re
import time
from datetime import timedelta

import httpx
import pytest

from cuunan.domain.enums import Channel, Hazard, LocationResolution, ResultSource, Vulnerable
from cuunan.domain.models import ExtractedRequest, Location
from cuunan.fusion import Deduplicator, household_keys, merge_into, new_incident
from cuunan.fusion.dedup import FlagKind, MatchKind
from cuunan.fusion.reasons import Reason, ReasonCode, ledger_codes
from cuunan.fusion.semantic import OllamaEmbedder, SemanticMatcher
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


def _names_in(reasons, *names):
    """Tên người (dạng gấp, như khóa ``ten:``/``nguoi:``) đứng thành cụm từ trong một lý do."""
    return [n for n in names for r in reasons if re.search(rf"(?<!\w){re.escape(n)}(?!\w)", r)]


def test_household_keys():
    keys = household_keys("Nhà bà H. 85 tuổi ở thôn Mỹ Xuân, gần chợ, bị ngập")
    assert {"thon:thon my xuan", "nguoi:ba h", "tuoi:85", "moc:cho"} <= keys


def test_household_keys_read_both_ages_and_baby_months():
    assert {"tuoi:83", "tuoi:79"} <= household_keys("Ba má em 83 với 79 tuổi ở Duy Tân")
    assert {"tuoi:3", "tuoi:8"} <= household_keys("hai đứa nhỏ 3 tuổi với 8 tuổi")
    assert "tuoi:9thang" in household_keys("có bé 9 tháng")
    assert not {k for k in household_keys("nước ngập cả 9 tháng nay") if k.startswith("tuoi:")}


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
    req = _req("b", contact=SAME, lat=12.8904, lon=109.2502)  # ~50 m: trong cỡ một hộ (HOUSEHOLD_RADIUS_M)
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
    closed = _incident("a", "Nhà bà H. ở thôn Mỹ Xuân nước lên", d).model_copy(
        update={"state": IncidentState.RESOLVED}
    )
    decision = d.decide(_req("b", contact=SAME), "nuoc len toi mai roi", [closed])
    assert decision.kind == MatchKind.MOI


def test_same_contact_merges_when_the_commune_agrees_or_is_unknown():
    """Tin sau không nêu hộ nào và số này chỉ có một sự vụ đang mở: gộp theo luật R3 (tin cập nhật), không phải vì
    cùng số tự nó là lý do gộp."""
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


def _at(rid, commune, lat, lon, *, precise, uncertainty_m, conflict=None, contact=None):
    req = _req(rid, commune=commune, lat=lat, lon=lon, people=4, contact=contact)
    res = LocationResolution.TOA_DO if precise else LocationResolution.XA
    update = {"resolution": res, "uncertainty_m": uncertainty_m, "doubt_vi": conflict}
    return req.model_copy(update={"location": req.location.model_copy(update=update)})


SAME_HOUSE = "Nhà bà Tư ở thôn Mỹ Xuân bị ngập, 4 người kẹt trên gác, nước đang lên nhanh"


def _against(first, second):
    """Quyết định cho tin ``second`` khi sự vụ mở từ tin ``first`` đang mở."""
    d = _dedup()
    inc = new_incident(first)
    d.remember(inc.incident_id, SAME_HOUSE)
    return d.decide(second, SAME_HOUSE, [inc])


def test_two_pins_across_a_commune_line_are_compared_by_distance():
    """Hai lần đo của một nhà sát ranh rơi vào hai xã: khoảng cách quyết định, không phải mã xã."""
    first = _at("a", "22276", 12.8900, 109.2500, precise=True, uncertainty_m=30)
    near = _at("b", "22250", 12.8904, 109.2500, precise=True, uncertainty_m=30)
    far = _at("c", "22250", 12.9400, 109.2500, precise=True, uncertainty_m=30)
    assert _against(first, near).kind == MatchKind.GOP
    assert _against(first, far).kind == MatchKind.MOI


def test_pin_just_outside_the_commune_named_is_still_compared():
    """Người ở sát ranh hay nêu xã bên cạnh: tin chỉ có tên xã và tin có ghim ở xã kế bên vẫn được so."""
    by_name = _at("a", "22276", 12.8900, 109.2500, precise=False, uncertainty_m=7_000)
    beside = _at("b", "22250", 12.9700, 109.2500, precise=True, uncertainty_m=30)  # cách tâm xã 9 km
    elsewhere = _at("c", "22250", 13.2000, 109.2500, precise=True, uncertainty_m=30)  # cách 34 km
    assert _against(by_name, beside).kind != MatchKind.MOI
    assert _against(by_name, elsewhere).kind == MatchKind.MOI


def test_same_contact_across_a_commune_line_is_not_called_another_commune():
    by_name = _at(
        "a", "22276", 12.8900, 109.2500, precise=False, uncertainty_m=7_000, contact="pii://contact/1"
    )
    beside = _at("b", "22250", 12.9700, 109.2500, precise=True, uncertainty_m=30, contact="pii://contact/1")
    assert _against(by_name, beside).kind == MatchKind.GOP


def test_location_in_doubt_does_not_rule_out_a_duplicate():
    """Tin nêu xã này mà ghim ở xã khác xa: chưa biết bên nào đúng nên không lấy ghim để bác cặp trùng."""
    by_name = _at("a", "22276", 12.8900, 109.2500, precise=False, uncertainty_m=7_000)
    doubt = _at("b", "22111", 13.2886, 109.0691, precise=True, uncertainty_m=50, conflict="Tin nêu xã khác")
    assert _against(by_name, doubt).kind != MatchKind.MOI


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
    assert any("khác người được nêu" in r for r in flag.reasons)
    assert not _names_in(flag.reasons, "ong t", "anh k")  # lý do vào nhật ký: không ghi tên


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


OLD = "Cu ong 92 tuoi nam mot cho, nuoc me giuong, nha chi co dan ba"


def _wide():
    """Cửa sổ gộp 3 giờ, cửa sổ cờ 7 ngày, như quan hệ giữa hai cửa sổ ở cấu hình mặc định."""
    return Deduplicator(radius_m=800, window_min=180, threshold=0.45, flag_window_min=7 * 1440)


def test_old_post_shared_again_is_flagged_never_merged():
    """Bài cũ đăng lại hai ngày sau, khi cụ đã được đưa đi: người trực phải thấy sự vụ cũ, máy không tự gộp."""
    d = _wide()
    first = _seen(d, "a", OLD, vulnerable=[Vulnerable.NGUOI_GIA])
    late = _req("b", at=T0 + timedelta(hours=46), vulnerable=[Vulnerable.NGUOI_GIA])
    decision = d.decide(late, "SOS cu ong 92 tuoi nam mot cho, nuoc sap toi giuong, nha toan dan ba", [first])
    assert decision.kind == MatchKind.CO
    flag = decision.candidates[0]
    assert flag.score >= d.threshold  # đủ điểm gộp, chỉ vì quá cửa sổ nên để người quyết
    assert "tin trước cách 46 giờ" in flag.reasons
    assert d.best_match(late, OLD, [first]) is None


def test_outside_the_flag_window_is_ignored():
    d = _wide()
    first = _seen(d, "a", OLD)
    assert d.decide(_req("b", at=T0 + timedelta(days=8)), OLD, [first]).kind == MatchKind.MOI


def test_flag_window_defaults_to_the_merge_window():
    d = _dedup()
    first = _seen(d, "a", OLD)
    assert d.decide(_req("b", at=T0 + timedelta(hours=46)), OLD, [first]).kind == MatchKind.MOI


def test_follow_up_message_is_flagged_to_one_incident():
    """ "Hồi sáng có nhắn đó": tin tự nói là báo tiếp. Chỉ gắn cờ tới một sự vụ khớp nhất cùng xã, không gộp."""
    d = _wide()
    near = _seen(d, "a", "suoi sau vuon len map me hang rao nha chua ngap", people=4)
    other = _seen(d, "c", "het gao may ngay nay xin it mi tom voi nuoc", people=4)
    far = _seen(d, "e", "suoi tran vao vuon nha chua ngap", people=4, commune="22285")
    text = "suoi tran vo bep roi, nha em hoi sang co nhan do"
    decision = d.decide(_req("b", people=4, at=T0 + timedelta(hours=2)), text, [near, other, far])
    assert decision.kind == MatchKind.CO
    assert [c.incident_id for c in decision.candidates] == [near.incident_id]
    assert "tin nói là báo tiếp" in decision.candidates[0].reasons
    plain = d.decide(_req("f", people=4), text.replace("hoi sang co nhan do", "o day"), [near, other, far])
    assert plain.kind == MatchKind.MOI


def test_follow_up_bonus_never_merges():
    d = _wide()
    first = _seen(d, "a", "nha ngap toi san", people=4)
    req = _req("b", people=4).model_copy(update={"says_already_safe": True})
    decision = d.decide(req, "nha ngap toi san hom qua, nay an toan roi", [first])
    assert decision.kind == MatchKind.CO
    assert decision.target is None


# --- F09 AC-F09-10: cờ phải dựa vào điều gì đó riêng về hộ, không phải điều nhà nào trong xã cũng có.
YARD = "nuoc vo toi san roi, hai dua nho dang so lam, xin ghe"
ROAD = "duong ngap roi, hai dua nho lanh run, xin ao am"


def _default():
    """Ngưỡng và cửa sổ như cấu hình mặc định."""
    return Deduplicator(radius_m=800, window_min=1440, threshold=0.55, flag_window_min=7 * 1440)


def test_common_group_alone_does_not_make_a_flag():
    """Cùng xã, câu chữ hơi giống, nhà nào cũng có trẻ em: hai hộ khác nhau trong một trận lũ là như vậy."""
    d = _default()
    first = _seen(d, "a", YARD, vulnerable=[Vulnerable.TRE_EM])
    assert d.decide(_req("b", vulnerable=[Vulnerable.TRE_EM]), ROAD, [first]).kind == MatchKind.MOI


@pytest.mark.parametrize(
    ("group", "people"),
    [(Vulnerable.TRE_SO_SINH, None), (Vulnerable.TRE_EM, 7)],
    ids=["nhom hiem", "so nguoi"],
)
def test_common_group_counts_beside_something_specific(group, people):
    d = _default()
    first = _seen(d, "a", YARD, people=people, vulnerable=[group])
    assert d.decide(_req("b", people=people, vulnerable=[group]), ROAD, [first]).kind == MatchKind.CO


def test_close_wording_is_still_flagged_with_a_common_group():
    d = _default()
    first = _seen(d, "a", YARD, vulnerable=[Vulnerable.TRE_EM])
    text = "nuoc vo toi nha roi, may dua nho lanh, xin ao am"
    assert d.decide(_req("b", vulnerable=[Vulnerable.TRE_EM]), text, [first]).kind == MatchKind.CO


def test_bare_landmark_in_an_unknown_place_is_not_a_flag():
    """Xã nào cũng có cầu, có chợ: "gần cầu" chỉ nói lên điều gì khi biết hai tin cùng một nơi."""
    d = _default()
    elderly = [Vulnerable.NGUOI_GIA]
    here = _seen(d, "a", "nha ngoai gan cau, mai ton xanh, ngoai yeu lam", vulnerable=elderly)
    text = "gan cau sat co ong cu song mot minh, may bua khong thay ra ngoai"
    assert d.decide(_req("b", commune=None, vulnerable=elderly), text, [here]).kind == MatchKind.MOI
    assert d.decide(_req("c", vulnerable=elderly), text, [here]).kind == MatchKind.CO


@pytest.mark.parametrize("known", [None, "22276"], ids=["ca hai chua ro xa", "mot ben chua ro xa"])
@pytest.mark.parametrize(
    ("one", "two"),
    [
        (
            "nhà gần cầu có bà cụ ở một mình, nước vô tới giường rồi, xin ghe chở giúp",
            "gần cầu có ông cụ ở một mình, nước vô tới sân, xin ghe chở giúp với",
        ),
        (
            "mẹ con em kẹt trên mái nhà, nước lên nhanh quá, xin ghe tới chở",
            "hai mẹ con tui kẹt trên mái nhà, nước lên nhanh lắm, xin ghe chở với",
        ),
    ],
    ids=["moc", "quan he"],
)
def test_what_every_commune_has_never_merges_two_unlocated_homes(one, two, known):
    """ "Gần cầu", "mẹ con" ở xã nào cũng có. Chưa biết hai tin cùng nơi mà gộp là mất một hộ: để người trực hỏi lại."""
    d = _default()
    elderly = [Vulnerable.NGUOI_GIA]
    first = _seen(d, "a", one, commune=known, vulnerable=elderly)
    decision = d.decide(_req("b", commune=None, vulnerable=elderly), two, [first])
    assert decision.kind == MatchKind.CO
    assert decision.target is None


def test_an_age_still_merges_two_unlocated_reports_of_one_home():
    """Người thân ở xa hay quên nêu xã; "cụ 92 tuổi" cùng câu chữ thì vẫn là một nhà."""
    d = _default()
    first = _seen(d, "a", "cứu cụ ông 92 tuổi nằm một chỗ, nước mé giường, gần cầu", commune=None)
    again = "nhờ cứu cụ ông 92 tuổi nằm một chỗ gần cầu, nước mé giường rồi"
    assert d.decide(_req("b", commune=None), again, [first]).kind == MatchKind.GOP


@pytest.mark.parametrize(
    ("one", "two", "vulnerable"),
    [
        (
            "Thôn Mỹ Xuân có ông nội yếu lắm, nước tới bậc thềm, xin đội qua đưa ông đi",
            "Mẹ già bị kẹt trên gác, hết thuốc huyết áp, nhà ở thôn Mỹ Xuân",
            [Vulnerable.NGUOI_GIA],
        ),
        (
            "Thôn Mỹ Xuân nước chảy xiết, mái tôn sắp bay",
            "Nhà em thôn Mỹ Xuân hết gạo, đường ngập không đi mua được",
            [],
        ),
        (
            "Nhà gần chợ, có ông nội yếu lắm, nước tới bậc thềm, xin đội qua đưa ông đi",
            "Mẹ già bị kẹt trên gác, hết thuốc huyết áp, quán tạp hóa gần chợ",
            [Vulnerable.NGUOI_GIA],
        ),
    ],
    ids=["thon va nguoi gia", "chi cung thon", "moc va nguoi gia"],
)
def test_neighbours_with_different_stories_stay_two_incidents(one, two, vulnerable):
    """Một thôn có hàng trăm hộ. Cùng thôn hay cùng gần chợ mà kể hai chuyện khác nhau: người trực xem, không tự gộp."""
    d = _default()
    first = _seen(d, "a", one, vulnerable=vulnerable)
    decision = d.decide(_req("b", vulnerable=vulnerable), two, [first])
    assert decision.kind == MatchKind.CO
    assert decision.target is None


def test_two_tellings_of_one_story_in_a_hamlet_still_merge():
    d = _default()
    first = _seen(d, "a", "thôn Mỹ Xuân nước vô tới giường, mẹ già nằm một chỗ, xin ghe chở đi")
    again = "xin ghe chở mẹ già nằm một chỗ ở thôn Mỹ Xuân, nước vô tới giường rồi"
    assert d.decide(_req("b"), again, [first]).kind == MatchKind.GOP


NOTICE = "khu nay nuoc dang len nhanh, don do len cao, sac day dien thoai, nhan vi tri cho nhom"


@pytest.mark.parametrize(
    ("text", "kw", "kind"),
    [
        (NOTICE, {}, MatchKind.MOI),
        (NOTICE, {"people": 3}, MatchKind.CO),
        ("nha em nuoc dang len nhanh, dang don do len cao, sac day dien thoai", {}, MatchKind.CO),
    ],
    ids=["thong bao ca vung", "co so nguoi", "noi nha minh"],
)
def test_follow_up_is_not_tied_to_an_area_notice(text, kw, kind):
    """Thông báo cho cả vùng không kể về hộ nào, nên "đã an toàn" không thể là báo tiếp của nó."""
    d = _default()
    first = _seen(d, "a", text, **kw)
    req = _req("b").model_copy(update={"says_already_safe": True})
    safe = "nuoc len nhanh nen don do len cao roi, moi nguoi deu khoe"
    assert d.decide(req, safe, [first]).kind == kind


def test_flag_threshold_must_be_below_merge_threshold():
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


# --- F08 T019: "tọa độ" do điện thoại gửi có thể sai vài km. Khoảng cách chỉ là bằng chứng khi cả hai điểm được biết tới
# cỡ bán kính đang so (800 m cho tin khác số, cỡ một hộ cho tin cùng số).
_M = 1 / 111_320.0  # một mét, tính bằng độ vĩ


def _phone_fix(rid, metres_north, accuracy, contact=None):
    req = _req(rid, contact=contact, lat=12.89 + metres_north * _M, lon=109.25)
    location = req.location.model_copy(update={"accuracy_m": accuracy, "uncertainty_m": float(accuracy)})
    return req.model_copy(update={"location": location})


def test_vague_phone_fixes_neither_block_nor_support_a_merge():
    """Hai người thân ở xa, điện thoại sai 3 km, báo cùng nhà bà H.: "cách 1.500 m" không được chặn việc gộp."""
    d = _dedup()
    text = "Nhà bà H. 85 tuổi ở thôn Mỹ Xuân, gần chợ, nước lên tới mái"
    first = new_incident(_phone_fix("a", 0, 3000, "pii://contact/1"))
    d.remember(first.incident_id, text)
    far = d._score(_phone_fix("b", 1500, 3000, "pii://contact/2"), text, first)
    assert far is not None
    assert not any("cách nhau" in r for r in far.reasons)
    near = d._score(_phone_fix("c", 200, 3000, "pii://contact/3"), text, first)
    assert near.score == far.score  # gần nhau trên giấy cũng không được cộng điểm
    good = new_incident(_phone_fix("d", 0, 30, "pii://contact/4"))
    d.remember(good.incident_id, text)
    assert (
        d._score(_phone_fix("e", 1500, 30, "pii://contact/5"), text, good) is None
    )  # hai ghim tốt: chặn như cũ
    assert any(
        "cách nhau 200 m" in r
        for r in d._score(_phone_fix("f", 200, 30, "pii://contact/6"), text, good).reasons
    )


def test_same_phone_with_a_vague_fix_is_not_another_household():
    """Cùng số, thiết bị sai 400 m, hai lần gửi lệch 300 m: chưa phải hai nơi."""
    d = _dedup()
    text = "Nhà bà H. ở thôn Mỹ Xuân nước lên"
    first = new_incident(_phone_fix("a", 0, 400, SAME))
    d.remember(first.incident_id, text)
    decision = d.decide(_phone_fix("b", 300, 400, SAME), text, [first])
    assert (decision.kind, decision.target.incident_id) == (MatchKind.GOP, first.incident_id)
    sure = new_incident(_phone_fix("c", 0, 20, SAME))
    d.remember(sure.incident_id, text)
    split = d.decide(_phone_fix("d", 300, 20, SAME), text, [sure])
    assert (split.kind, split.candidates[0].kind) == (MatchKind.CO, FlagKind.CUNG_SO_KHAC_HO)


# ------------------------------------------------------------------ F08 T019: ghim có sai số lớn không phải điểm thật
def _pinned(rid, contact, *, lat, uncertainty):
    """Vị trí thiết bị gửi kèm tin: nhãn vẫn là ``toa_do`` nhưng sai số có khi tới 5 km (F08 AC-F08-25)."""
    req = _req(rid, contact=contact, lat=lat, lon=109.257)
    return req.model_copy(update={"location": req.location.model_copy(update={"uncertainty_m": uncertainty})})


@pytest.mark.parametrize(
    ("uncertainty", "near"), [(None, True), (35.0, True), (800.0, True), (801.0, False), (3000.0, False)]
)
def test_coarse_pins_are_not_proximity_evidence(uncertainty, near):
    """Hai ghim sai số 3 km trùng nhau 0 m không nói hai người ở cùng nhà; chỉ so khi sai số trong bán kính gộp."""
    d = _dedup()
    first = new_incident(_pinned("a", "pii://contact/1", lat=12.889, uncertainty=uncertainty))
    d.remember(first.incident_id, "nuoc ngap nha")
    m = d._score(
        _pinned("b", "pii://contact/2", lat=12.889, uncertainty=uncertainty), "ngap roi cuu voi", first
    )
    assert m is not None
    assert any("cách nhau" in r for r in m.reasons) is near


def test_coarse_pin_does_not_rule_out_the_same_household():
    """Ghim sai số 3 km cách sự vụ 1,5 km vẫn có thể là cùng nhà: xét tiếp theo khóa hộ, không loại vì xa."""
    text = "Nhà bà H. 85 tuổi ở thôn Mỹ Xuân bị ngập"
    d = _dedup()
    first = new_incident(_pinned("a", "pii://contact/1", lat=12.889, uncertainty=35.0))
    d.remember(first.incident_id, text)
    far = 12.889 + 1_500 / 111_320
    assert d.best_match(_pinned("b", "pii://contact/2", lat=far, uncertainty=35.0), text, [first]) is None
    m = d.best_match(_pinned("c", "pii://contact/3", lat=far, uncertainty=3000.0), text, [first])
    assert m is not None
    assert m.incident_id == first.incident_id


def test_same_contact_coarse_pins_are_not_called_exact():
    """Cùng số, hai lần gửi vị trí sai số 3 km: không được ghi "hai vị trí chính xác cách nhau"."""
    d = _dedup()
    first = new_incident(_pinned("a", SAME, lat=12.889, uncertainty=3000.0))
    d.remember(first.incident_id, "nuoc ngap nha")
    far = 12.889 + 1_500 / 111_320
    decision = d.decide(_pinned("b", SAME, lat=far, uncertainty=3000.0), "ngap roi cuu voi", [first])
    reasons = " ".join(r for c in decision.candidates for r in c.reasons)
    assert "chính xác" not in reasons
    assert "cách nhau" not in reasons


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


# --- Gộp #46 với #27: luật R3 (cùng số) dùng cùng bộ khóa hộ với phần còn lại của bộ gộp.
def test_same_contact_admin_unit_name_is_not_household_evidence():
    """ "Buôn Ma Thuột" là tên thành phố, không phải tên buôn: một số tình nguyện viên báo hai hộ ở đó thì không tự gộp."""
    d = Deduplicator(radius_m=800, window_min=180, threshold=0.45, admin_names=frozenset({"buon ma thuot"}))
    first = _incident("a", "Phường Tân Lập, Buôn Ma Thuột: nhà bà Lan 4 người kẹt trên mái, nước lên", d)
    req = _req("b", contact=SAME, at=T0 + timedelta(minutes=10))
    # Tin sau nêu một hộ (tổ 5) mà không có gì chung với nhà bà Lan; "Buôn Ma Thuột" ở cả hai tin không phải khóa chung.
    # (Chỉ tuổi, "cụ ông 90 tuổi", thì là tin nói thêm về chính hộ của số này và được gộp: khóa tuổi không nêu hộ.)
    text = "Phường Tân Lập, Buôn Ma Thuột: tổ 5, cụ ông 90 tuổi nằm liệt, nước vào nhà"
    decision = d.decide(req, text, [first])
    assert decision.kind == MatchKind.CO
    assert [c.kind for c in decision.candidates] == [FlagKind.CUNG_SO_KHAC_HO]
    assert d.best_match(req, text, [first]) is None
    # Tin cập nhật chỉ nêu tên thành phố là tin không nêu hộ nào: số có một sự vụ đang mở thì gộp (R3).
    update = d.decide(_req("c", contact=SAME), "Buôn Ma Thuột: nhà vẫn còn kẹt trên mái", [first])
    assert update.kind == MatchKind.GOP


def test_named_heads_of_different_households_are_flagged_khac_nguoi():
    """ "ông Tư" và "bà Năm" cùng thôn: không tự gộp, nhưng đủ điểm thì người trực thấy cờ KHAC_NGUOI."""
    d = _dedup()
    first = _seen(
        d,
        "a",
        "Nhà ông Tư thôn Mỹ Xuân xã Hòa Thịnh, 3 người kẹt trên mái, nước lên",
        contact="pii://contact/1",
    )
    req = _req("b", contact="pii://contact/2", at=T0 + timedelta(minutes=10))
    decision = d.decide(req, "Nhà bà Năm thôn Mỹ Xuân xã Hòa Thịnh, 3 người kẹt trên mái, nước lên", [first])
    assert decision.kind == MatchKind.CO
    [flag] = decision.candidates
    assert flag.kind == FlagKind.KHAC_NGUOI
    assert any("khác người được nêu" in r for r in flag.reasons)
    assert not _names_in(flag.reasons, "ong tu", "ba nam")


def test_same_contact_same_person_by_given_name_merges():
    """Cùng số, "ông Nguyễn Văn Tư" rồi "bà Tư" (vợ ông Tư): cùng tên gọi là bằng chứng cùng hộ theo R3."""
    d = _dedup()
    first = _incident("a", "Nhà ông Nguyễn Văn Tư bị ngập, 3 người kẹt trên mái", d)
    req = _req("b", contact=SAME, at=T0 + timedelta(minutes=10))
    decision = d.decide(req, "bà Tư báo thêm: nước lên nhanh, cần xuồng", [first])
    assert decision.kind == MatchKind.GOP
    assert decision.target is not None
    assert decision.target.incident_id == first.incident_id
    assert any("cùng số liên lạc" in r for r in decision.target.reasons)


def test_same_contact_follow_up_names_the_household_of_a_keyless_incident():
    """Tin đầu không nêu hộ nào ("cứu với, 3 người kẹt trên mái"), tin sau cùng số nêu thôn: không có gì mâu thuẫn, số
    chỉ có một sự vụ đang mở, nên là tin bổ sung cho cùng sự vụ (tách ra thì dấu hiệu tính mạng mất vị trí đúng)."""
    d = _dedup()
    first = _incident("a", "Cứu với, 3 người mắc kẹt trên mái nhà, nước lên nhanh lắm", d)
    req = _req("b", contact=SAME, at=T0 + timedelta(minutes=5))
    decision = d.decide(req, "Em gửi nhầm vị trí, nhà ở thôn Mỹ Xuân xã Hòa Thịnh", [first])
    assert decision.kind == MatchKind.GOP
    second = _incident("c", "Nhà ông T. ở thôn Phước Mỹ có người già", d)
    two_open = d.decide(req, "Em gửi nhầm vị trí, nhà ở thôn Mỹ Xuân xã Hòa Thịnh", [first, second])
    assert two_open.kind == MatchKind.CO  # số có hai sự vụ đang mở: không đoán


def test_same_contact_out_of_area_pin_is_not_distance_evidence():
    """Tọa độ gửi nhầm ra ngoài địa bàn rồi tọa độ đúng: cách nhau hàng trăm km nhưng không phải hai nhà."""
    d = _dedup()
    far = _req("a", contact=SAME, commune=None, lat=21.0285, lon=105.8542)
    far = far.model_copy(update={"location": far.location.model_copy(update={"in_area": False})})
    first = new_incident(far)
    d.remember(first.incident_id, "Nhà bà H. kẹt trên mái, nước lên nhanh")
    req = _req("b", contact=SAME, lat=12.8896, lon=109.257, at=T0 + timedelta(minutes=5))
    decision = d.decide(req, "nha ba H day, gui lai vi tri dung", [first])
    assert decision.kind == MatchKind.GOP
    assert decision.target is not None
    assert not any("cách nhau" in r for r in decision.target.reasons)


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("Nhà ông Nguyễn Văn Tư thôn Mỹ Xuân", {"ten:ong nguyen van tu"}),
        ("dì Lan bị kẹt trên mái", {"ten:di lan"}),
        ("cu Tu 90 tuoi o mot minh", {"ten:cu tu"}),
        ("ông Tư, Hòa Thịnh", {"ten:ong tu"}),  # tên dừng ở dấu phẩy
        ("Mọi người ơi em ở Sài Gòn, gọi về nhà không ai bắt máy", set()),  # "ở", không phải "ô"/"o"
        ("Em o Ha Noi khong ve duoc", set()),
        ("thôn 2 xã Hòa Thịnh, Phú Yên (cũ). Từ đêm qua gọi không được", set()),  # "cũ" + dấu câu
        ("chay len cao het di!!! Chuyen tiep cho moi nguoi", set()),
        ("nhà gần cầu Đà Rằng bị ngập", set()),
    ],
)
def test_full_name_keys_skip_place_words_and_punctuation(text, want):
    """S1-0038 (gộp #46 với #27): "ở Sài Gòn", "o Ha Noi", "(cu). Ca nha" từng thành tên người, nên hai tin cùng hộ
    bà nội 84 tuổi ở thôn 2 Hòa Thịnh bị coi là hai người khác nhau và tách thành hai sự vụ."""
    assert {k for k in household_keys(text) if k.startswith("ten:")} == want


# --- Rà soát sau khi gộp #27 với #46 (dò thử Q1): tin cùng số nói thêm về CHÍNH hộ mình ("bà nội", "mẹ tôi 70 tuổi",
# "gần trường học") từng bị coi là nêu một hộ khác, thành sự vụ mới không vị trí; chi tiết tính mạng nằm ở sự vụ không
# điều đội được. Chỉ thôn và tên người là khóa nêu hộ trong luật R3.
MY_XUAN_ROOF = "Cứu với, nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh, 4 người kẹt trên mái, nước vẫn lên"


@pytest.mark.parametrize(
    "text",
    [
        "à quên, bà nội vẫn còn kẹt trên gác, khó thở",
        "mẹ tôi 70 tuổi bị khó thở",
        "con tôi 3 tuổi sốt cao",
        "vợ con tôi vẫn trên mái",
        "vợ tôi đang bầu 8 tháng",
        "nhà ở gần trường học",
    ],
)
def test_same_contact_follow_up_about_the_senders_own_household_merges(text):
    d = _dedup()
    first = _incident("a", MY_XUAN_ROOF, d)
    decision = d.decide(_req("b", contact=SAME, at=T0 + timedelta(minutes=10)), text, [first])
    assert decision.kind == MatchKind.GOP
    assert decision.target is not None
    assert decision.target.incident_id == first.incident_id


def test_safe_then_more_from_the_same_phone_stays_one_located_incident(center):
    a = center.ingest(MY_XUAN_ROOF, Channel.WEB, phone="0900000201")
    b = center.ingest("Nước rút rồi, nhà tôi đã an toàn, cảm ơn", Channel.WEB, phone="0900000201")
    c = center.ingest("à quên, bà nội vẫn còn kẹt trên gác, khó thở", Channel.WEB, phone="0900000201")
    assert b.merged
    assert c.merged
    assert c.incident_id == a.incident_id
    assert len(center.store.incidents) == 1
    assert c.priority == "P1"
    assert center.incident(a.incident_id).location.commune_name == "Xã Hòa Thịnh"


# --- Rà soát sau khi gộp #27 với #46: luật "sự vụ chưa nêu hộ, tin sau nêu hộ thì gộp" từng áp cho MỌI sự vụ chưa nêu
# hộ. Tình nguyện viên báo "nước lên tới mái, xã Hòa Thịnh" rồi báo "thôn Mỹ Xuân có nhà bà Năm 80 tuổi" bằng cùng số thì
# hộ bà Năm bị gộp vào sự vụ đầu và mất vị trí riêng. Nay chỉ gộp khi sự vụ đầu chưa điều đội được, hoặc tin sau nói rõ
# là sửa vị trí; còn lại gắn cờ như #27.
def test_same_contact_household_report_after_a_located_keyless_incident_is_flagged():
    d = _dedup()
    first = _incident("a", "Cứu với, nước lên tới mái, nhà em ở xã Hòa Thịnh", d)
    req = _req("b", contact=SAME, at=T0 + timedelta(minutes=5))
    decision = d.decide(req, "Báo giúp: thôn Mỹ Xuân có nhà bà Năm 80 tuổi, 5 người kẹt trên gác", [first])
    assert decision.kind == MatchKind.CO
    assert [c.kind for c in decision.candidates] == [FlagKind.CUNG_SO_KHAC_HO]


def test_same_contact_household_report_fills_in_an_unlocated_keyless_incident():
    """Sự vụ đầu chưa có vị trí (NEED_INFO, hệ thống đã hỏi vị trí): tin sau nêu thôn là câu trả lời, gộp."""
    d = _dedup()
    nowhere = _req("a", contact=SAME)
    nowhere = nowhere.model_copy(update={"location": Location()})
    first = new_incident(nowhere)
    d.remember(first.incident_id, "Cứu với, 3 người mắc kẹt trên mái nhà, nước lên nhanh lắm")
    req = _req("b", contact=SAME, at=T0 + timedelta(minutes=5))
    decision = d.decide(req, "nhà ở thôn Mỹ Xuân xã Hòa Thịnh", [first])
    assert decision.kind == MatchKind.GOP


def test_pinned_keyless_p1_and_another_household_from_the_same_phone_stay_apart(center):
    a = center.ingest(
        "Cứu với, nước lên tới mái, kẹt trên mái 3 người, xã Hòa Thịnh huyện Tây Hòa 12.8896, 109.2570",
        Channel.WEB,
        phone="0900000105",
    )
    b = center.ingest(
        "Nhà ông Năm thôn Phú Thứ, xã Hòa Thịnh, có bà cụ 90 tuổi nằm liệt, nước đang lên, kẹt trong nhà",
        Channel.WEB,
        phone="0900000105",
    )
    assert not b.merged
    assert b.incident_id != a.incident_id
    assert b.priority == "P1"


# --- Rà soát sau khi gộp #27 với #46: một số tình nguyện viên báo nhiều hộ trong cùng thôn. Ghim cách nhau vài trăm mét
# (trong bán kính gộp 800 m), "nhà hàng xóm", hay danh sách cả thôn từng được gộp vào hộ đầu tiên của số đó: đội chỉ tới
# ghim đầu. Luật R3 nay coi đó là mâu thuẫn và gắn cờ.
@pytest.mark.parametrize(
    ("second_lat", "second_lon", "kind"),
    [(12.8930, 109.2590, MatchKind.CO), (12.8899, 109.2572, MatchKind.GOP)],
    ids=["nha-thu-hai-436m", "cung-nha-40m"],
)
def test_same_contact_pins_farther_than_a_household_are_two_places(second_lat, second_lon, kind):
    d = _dedup()
    first = _incident("a", "Xã Hòa Thịnh: 4 người kẹt trên mái, nước lên nhanh", d, lat=12.8896, lon=109.2570)
    req = _req("b", contact=SAME, lat=second_lat, lon=second_lon, at=T0 + timedelta(minutes=5))
    decision = d.decide(req, "2 cháu nhỏ và bà cụ nằm liệt, nước lên tới cổ", [first])
    assert decision.kind == kind
    if kind == MatchKind.CO:
        assert decision.candidates[0].kind == FlagKind.CUNG_SO_KHAC_HO
        assert any("cách nhau" in r for r in decision.candidates[0].reasons)


@pytest.mark.parametrize(
    "text",
    [
        "Nhà hàng xóm bên cạnh cũng ở thôn Mỹ Xuân, có 2 cháu nhỏ kẹt, nước lên tới cổ",
        "Nhà thứ hai có 2 cháu nhỏ và bà cụ nằm liệt",
        "Danh sách 15 hộ thôn Mỹ Xuân xã Hòa Thịnh bị cô lập, nhiều người già, cần cứu gấp",
    ],
    ids=["hang-xom", "nha-thu-hai", "danh-sach-ca-thon"],
)
def test_same_contact_other_household_or_group_report_is_flagged(text):
    d = _dedup()
    first = _incident("a", "Nhà bà Hoa thôn Mỹ Xuân xã Hòa Thịnh kẹt trên mái, nước lên", d)
    decision = d.decide(_req("b", contact=SAME, at=T0 + timedelta(minutes=5)), text, [first])
    assert decision.kind == MatchKind.CO
    assert [c.kind for c in decision.candidates] == [FlagKind.CUNG_SO_KHAC_HO]


def test_same_contact_neighbours_help_is_still_an_update():
    """ "hàng xóm" đứng một mình (hàng xóm sang giúp) không phải nêu một hộ khác."""
    d = _dedup()
    first = _incident("a", "Nhà bà Hoa thôn Mỹ Xuân xã Hòa Thịnh kẹt trên mái, nước lên", d)
    req = _req("b", contact=SAME, at=T0 + timedelta(minutes=5))
    assert d.decide(req, "hàng xóm đã sang giúp nhưng vẫn còn kẹt", [first]).kind == MatchKind.GOP


def test_one_phone_pinning_three_households_makes_three_incidents(center):
    msgs = [
        "Xã Hòa Thịnh: nhà này 4 người kẹt trên mái, nước lên nhanh 12.8896, 109.2570",
        "Xã Hòa Thịnh: nhà thứ hai có 2 cháu nhỏ và bà cụ nằm liệt, nước lên tới cổ 12.8930, 109.2590",
        "Xã Hòa Thịnh: có người bị thương chảy máu nhiều 12.8860, 109.2610",
    ]
    results = [center.ingest(m, Channel.WEB, phone="0900000151") for m in msgs]
    assert [r.merged for r in results] == [False, False, False]
    assert len({r.incident_id for r in results}) == 3


# --- Rà soát sau khi gộp #27 với #46: chặn cứng khác thôn từng so cả chữ chỉ loại đơn vị, nên "làng Mỹ Xuân" và "thôn
# Mỹ Xuân", "buôn Ea Bar" và "thôn Ea Bar", "tổ 5" và "thôn Mỹ Xuân" là "khác thôn": không gộp, không cờ.
@pytest.mark.parametrize(
    ("a", "b", "conflict"),
    [
        ("làng Mỹ Xuân", "thôn Mỹ Xuân", False),
        ("buon Ea Bar", "thon Ea Bar", False),
        ("xóm Mỹ Xuân Hòa Thịnh", "thôn Mỹ Xuân", False),
        ("tổ 5 xã Hòa Thịnh", "thôn Mỹ Xuân xã Hòa Thịnh", False),
        ("thôn 3", "thôn Mỹ Xuân", False),
        ("thôn Mỹ Xuân", "thôn Phú Thứ", True),
        ("làng Mỹ Xuân", "thôn Phú Thứ", True),
        ("tổ 5", "tổ 7", True),
        ("thôn 3", "thôn 5", True),
    ],
)
def test_hamlet_conflict_compares_names_not_unit_words(a, b, conflict):
    from cuunan.fusion.dedup import _hamlet_conflict

    assert (_hamlet_conflict(household_keys(a), household_keys(b)) is not None) is conflict


def test_same_hamlet_with_another_unit_word_can_merge():
    d = _dedup()
    first = _seen(d, "a", "Nhà tôi ở làng Mỹ Xuân xã Hòa Thịnh nước lên tới nóc rồi, có 4 người", people=4)
    m = d.best_match(
        _req("b", people=4), "Nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh nước lên tới nóc rồi, có 4 người", [first]
    )
    assert m is not None
    assert any("my xuan" in r for r in m.reasons)


# --- Rà soát sau khi gộp #27 với #46: luật R3 đã bỏ qua tọa độ ngoài địa bàn khi so khoảng cách, nhưng phần cho điểm
# (tin khác số) vẫn coi nó là "xa hơn bán kính": tin của hàng xóm có ghim đúng không bao giờ gộp, cũng không gắn cờ, với
# sự vụ P1 mang ghim gửi nhầm.
def test_out_of_area_pin_does_not_block_a_report_from_another_number():
    d = _dedup()
    far = _req("a", contact="pii://contact/1", lat=21.0285, lon=105.8542)
    far = far.model_copy(update={"location": far.location.model_copy(update={"in_area": False})})
    first = new_incident(far)
    text = "Nhà bà H. thôn Mỹ Xuân xã Hòa Thịnh, 4 người kẹt trên mái, nước lên"
    d.remember(first.incident_id, text)
    req = _req("b", contact="pii://contact/2", lat=12.8896, lon=109.257, at=T0 + timedelta(minutes=5))
    m = d.best_match(req, text, [first])
    assert m is not None
    assert not any("cách nhau" in r for r in m.reasons)


def test_neighbours_correct_pin_reopens_an_out_of_area_p1(center):
    a = center.ingest(
        "Nhà bà Lan thôn Mỹ Xuân xã Hòa Thịnh, 4 người kẹt trên mái, nước lên, 21.0285, 105.8542",
        Channel.WEB,
        phone="0900000161",
    )
    assert center.incident(a.incident_id).location.in_area is False
    b = center.ingest(
        "Nhà bà Lan thôn Mỹ Xuân xã Hòa Thịnh 4 người kẹt trên mái nước lên 12.8896, 109.2570",
        Channel.WEB,
        phone="0900000162",
    )
    assert b.merged
    inc = center.incident(a.incident_id)
    assert inc.location.in_area is True
    assert b.priority == "P1"


# --- Rà soát sau khi gộp #27 với #46: lý do gộp từng chép tên người ở dạng gấp ("cùng ong nguyen van tu, thon my xuan");
# bộ che tên của nhật ký không bắt được chữ thường. Câu lý do chỉ ghi "người được nêu"; nhật ký chỉ ghi loại lý do.
@pytest.mark.parametrize(
    "phones", [("0900000109", "0900000109"), ("0900000134", "0900000135")], ids=["R3", "diem"]
)
def test_merge_reasons_in_the_ledger_carry_no_person_names(center, phones):
    a = center.ingest(
        "Nhà ông Nguyễn Văn Tư thôn Mỹ Xuân xã Hòa Thịnh, 3 người kẹt trên mái, nước lên",
        Channel.WEB,
        phone=phones[0],
    )
    b = center.ingest(
        "Ông Nguyễn Văn Tư thôn Mỹ Xuân xã Hòa Thịnh, 3 người kẹt trên mái, chưa ai tới",
        Channel.WEB,
        phone=phones[1],
    )
    assert b.merged
    assert b.incident_id == a.incident_id
    [merge] = [e for e in center.ledger if e.action == "MERGE"]
    assert {"cung_nguoi_duoc_neu", "cung_thon"} <= set(merge.payload["reasons"])
    [row] = [r for r in center.incident_detail(a.incident_id)["requests"] if r["merge_reasons"]]
    assert row["report_id"] == merge.payload["msg_id"]
    reasons = row["merge_reasons"]
    assert any("người được nêu" in r for r in reasons)
    assert any("thon my xuan" in r for r in reasons)
    assert not _names_in(reasons, "ong nguyen van tu", "nguyen van tu", "ong tu")


# F02 T049, F09 T048 (FR-023): nhật ký không xóa được nên chỉ giữ loại lý do. Thôn, mốc, tuổi, số người ghép lại có thể
# nhận ra một hộ, nên câu có các giá trị đó chỉ ở kho sự vụ.
_HOUSEHOLD = "Nhà bà H. 85 tuổi thôn Mỹ Xuân, gần trường tiểu học, xã Hòa Thịnh, 7 người kẹt trên mái"


@pytest.mark.parametrize(
    "phones", [("0900000109", "0900000109"), ("0900000134", "0900000135")], ids=["R3", "diem"]
)
def test_merge_entry_has_no_household_key_values(center, phones):
    a = center.ingest(_HOUSEHOLD + ", nước lên", Channel.WEB, phone=phones[0])
    b = center.ingest(_HOUSEHOLD + ", chưa ai tới", Channel.ZALO, phone=phones[1])
    assert b.incident_id == a.incident_id
    [merge] = [e for e in center.ledger if e.action == "MERGE"]
    assert {"cung_thon", "cung_moc", "cung_tuoi"} <= set(merge.payload["reasons"])
    assert set(merge.payload) == {"msg_id", "score", "reasons"}
    [row] = [r for r in center.incident_detail(a.incident_id)["requests"] if r["merge_reasons"]]
    said = " | ".join(row["merge_reasons"])
    assert "my xuan" in said
    assert "85" in said


def test_flag_entry_has_no_household_key_values(center):
    phone = "0900000301"
    a = center.ingest("Nhà em ở thôn Mỹ Xuân xã Hòa Thịnh, nước vào nhà", Channel.ZALO, phone=phone)
    b = center.ingest("Nhà ở thôn Cảnh Phước xã Hòa Thịnh, nước vào nhà", Channel.ZALO, phone=phone)
    assert b.incident_id != a.incident_id
    [flag] = [e for e in center.ledger if e.action == "DEDUP_FLAG"]
    assert flag.payload["reasons"] == ["cung_so_lien_lac", "khac_thon"]
    [shown] = center.incident(b.incident_id).possible_duplicates
    assert any("khác thôn (" in r and "my xuan" in r for r in shown.reasons)


def test_an_uncoded_reason_never_reaches_the_ledger_as_text():
    coded = Reason("cùng thon my xuan, 85", ReasonCode.CUNG_THON, ReasonCode.CUNG_TUOI)
    assert ledger_codes([coded, "câu quên khai loại, thôn Mỹ Xuân", coded]) == [
        "cung_thon",
        "cung_tuoi",
        "khac",
    ]
    with pytest.raises(TypeError):
        Reason("câu quên khai loại")  # pyright: ignore[reportCallIssue]


def test_split_report_forgets_why_it_was_merged(center, operator):
    a = center.ingest(_HOUSEHOLD + ", nước lên", Channel.WEB, phone="0900000134")
    b = center.ingest(_HOUSEHOLD + ", chưa ai tới", Channel.ZALO, phone="0900000135")
    moved = center.incident(a.incident_id).report_ids[-1]
    center.split_report(b.incident_id, moved, "hai nhà khác nhau", operator)
    [row] = center.incident_detail(center.store.msg_to_incident[moved])["requests"]
    assert row["merge_reasons"] == []


def test_same_contact_given_name_match_reason_has_no_name():
    d = _dedup()
    first = _incident("a", "Nhà ông Nguyễn Văn Tư bị ngập, 3 người kẹt trên mái", d)
    decision = d.decide(
        _req("b", contact=SAME, at=T0 + timedelta(minutes=10)), "bà Tư báo thêm: nước lên nhanh", [first]
    )
    assert decision.target is not None
    assert "cùng người được nêu" in decision.target.reasons
    assert not _names_in(decision.target.reasons, "ba tu", "ong nguyen van tu")


# --- Rà soát sau khi gộp #27 với #46 (dò thử C3): hai số khác nhau báo hai nhà cạnh nhau cùng thôn, "bà cụ 80 tuổi" và
# "ông cụ 92 tuổi", ghim cách nhau ~300 m: từng gộp với điểm 1.0, đội chỉ tới ghim đầu. Tuổi người cùng lứa lệch nhau là
# mâu thuẫn mềm (cờ KHAC_NGUOI); tuổi khác lứa (cháu và bà) vẫn là một hộ.
def test_same_stage_ages_far_apart_are_flagged_not_merged():
    d = _dedup()
    first = _seen(
        d,
        "a",
        "Nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh, có bà cụ 80 tuổi nằm liệt, nước lên tới mái",
        contact="pii://contact/1",
        lat=12.8896,
        lon=109.2570,
    )
    req = _req("b", contact="pii://contact/2", lat=12.8920, lon=109.2585, at=T0 + timedelta(minutes=10))
    text = "Nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh, có ông cụ 92 tuổi nằm liệt, nước lên tới mái"
    decision = d.decide(req, text, [first])
    assert decision.kind == MatchKind.CO
    [flag] = decision.candidates
    assert flag.kind == FlagKind.KHAC_NGUOI
    assert any("khác tuổi" in r for r in flag.reasons)


def _beside_a_bedridden_woman_of_80(text):
    d = _dedup()
    said = "Nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh, có bà cụ 80 tuổi nằm liệt, nước lên tới mái"
    first = _seen(d, "a", said, contact="c1")
    return d.decide(_req("b", contact="c2", at=T0 + timedelta(minutes=10)), text, [first])


def test_close_ages_of_one_stage_still_merge():
    text = "Cứu nhà tôi thôn Mỹ Xuân xã Hòa Thịnh, bà cụ 81 tuổi nằm liệt, nước lên tới mái"
    assert _beside_a_bedridden_woman_of_80(text).kind == MatchKind.GOP


def test_ages_of_another_stage_are_no_conflict():
    """Cháu 3 tuổi và bà cụ 80 tuổi có thể ở một nhà: không phải mâu thuẫn. Nhưng hai số chỉ chung thôn và cảnh ngập thì gắn
    cờ, không tự gộp (AC-F09-02)."""
    decision = _beside_a_bedridden_woman_of_80(
        "Cứu nhà tôi thôn Mỹ Xuân xã Hòa Thịnh, có cháu 3 tuổi, nước lên tới mái"
    )
    [flag] = decision.candidates
    assert decision.kind == MatchKind.CO
    assert flag.kind == FlagKind.VUNG_BIEN
    assert not any("khác tuổi" in r for r in flag.reasons)


def test_settings_refuse_a_flag_threshold_above_the_merge_threshold(monkeypatch):
    """Sai cấu hình báo lỗi rõ lúc đọc Settings, không phải ValueError của bộ gộp lúc khởi động hay làm mới demo."""
    from pydantic import ValidationError

    from cuunan.config import Settings

    monkeypatch.setenv("CUUNAN_DEDUP_FLAG_THRESHOLD", "0.7")
    monkeypatch.setenv("CUUNAN_DEDUP_TEXT_THRESHOLD", "0.55")
    with pytest.raises(ValidationError, match="CUUNAN_DEDUP_FLAG_THRESHOLD"):
        Settings(_env_file=None)  # type: ignore[call-arg]


# --- F09 T035, T037 (AC-F09-20): bất biến dấu tiếng Việt và teencode trên 20 cặp tổng hợp.
_INVARIANCE_PAIRS: list[tuple[str, str, str, str]] = [
    # (acc_a, acc_b, noisy_a, noisy_b) — mỗi cặp phải cho cùng MatchKind giữa bản có dấu và bản không dấu/teencode
    (
        "Nhà bà ngoại 80 tuổi ở thôn Mỹ Xuân xã Hòa Thịnh, nước lên tới mái",
        "Cứu nhà bà ngoại 80 tuổi thôn Mỹ Xuân xã Hòa Thịnh, nước đang dâng",
        "nha ba ngoai 80t o thon my xuan xa hoa thinh, nc len toi mai",
        "Cứu nha ba ngoai 80t thon my xuan xa hoa thinh, nc dang dang",
    ),
    (
        "Nhà có em bé 2 tháng ở thôn 3 xã Hòa Thịnh, không ra được",
        "Cứu giúp em bé 2 tháng thôn 3 xã Hòa Thịnh, nước ngập tới giường",
        "nha co e be 2th o thon 3 xa hoa thinh, ko ra dc",
        "cuu giup e be 2th thon 3 xa hoa thinh, nc ngap toi giuong",
    ),
    (
        "Chị có bầu 8 tháng ở thôn Phú Thứ xã Hòa Đồng, mắc kẹt trên mái",
        "Gấp lắm chị bầu 8 tháng thôn Phú Thứ xã Hòa Đồng, nước lên nhanh",
        "chi co bau 8th o thon phu thu xa hoa dong, mac ket tren mai",
        "gap lam chi bau 8th thon phu thu xa hoa dong, nc len nhanh",
    ),
    (
        "Nhà bà H. gần chợ xã Hòa Thịnh có 4 người kẹt trên mái",
        "Mọi người ơi cứu nhà bà H. gần chợ Hòa Thịnh, 4 người mắc kẹt",
        "nha ba H. gan cho xa hoa thinh co 4 ng ket tren mai",
        "mn oi cuu nha ba h. gan cho hoa thinh, 4 ng mac ket",
    ),
    (
        "Nhà ông T. cạnh cầu xã Hòa Thịnh, nước ngập nửa nhà",
        "Gọi cứu hộ cho ông T. cạnh cầu xã Hòa Thịnh, không liên lạc được",
        "nha ong T. canh cau xa hoa thinh, nc ngap nua nha",
        "goi cuu ho cho ong t. canh cau xa hoa thinh, ko lien lac dc",
    ),
    (
        "Ông bà nội 85 tuổi ở thôn 2 xã Hòa Thịnh, không có ghe",
        "Cứu ông bà nội 85 tuổi thôn 2 xã Hòa Thịnh nước lên tới cổ",
        "ong ba noi 85t o thon 2 xa hoa thinh, ko co ghe",
        "Cứu ong ba noi 85t thon 2 xa hoa thinh nc len toi co",
    ),
    (
        "Gia đình ở buôn Ea Bar xã Hòa Thịnh có 5 người kẹt trên mái",
        "Cứu hộ buôn Ea Bar xã Hòa Thịnh 5 người đang mắc kẹt",
        "gia dinh o buon ea bar xa hoa thinh co 5 ng ket tren mai",
        "Cứu ho buon ea bar xa hoa thinh 5 ng dang mac ket",
    ),
    (
        "Nhà ở khu phố 4 xã Hòa Thịnh gần trường, có 3 người",
        "Cứu nhà khu phố 4 xã Hòa Thịnh gần trường, nước lên nhanh",
        "nha o kp4 xa hoa thinh gan truong, co 3 ng",
        "cuu nha kp 4 xa hoa thinh gan truong, nc len nhanh",
    ),
    (
        "Nhà ở xóm 5 xã Hòa Thịnh có mẹ con bị kẹt trên gác",
        "Mọi người ơi xóm 5 xã Hòa Thịnh mẹ con đang kẹt nước lên",
        "nha o xom 5 xa hoa thinh co me con bi ket tren gac",
        "mn oi xom 5 xa hoa thinh me con dang ket nc len",
    ),
    (
        "Nhà ở ấp Tân Lập xã Hòa Thịnh gần trạm y tế, bà 82 tuổi",
        "Gấp ấp Tân Lập xã Hòa Thịnh gần trạm, bà 82 tuổi không đi được",
        "nha o ap tan lap xa hoa thinh gan tram y te, ba 82t",
        "Cứu ap tan lap xa hoa thinh gan tram, ba 82t ko di dc",
    ),
    (
        "Làng Mỹ Xuân xã Hòa Thịnh có 6 người trên mái nhà",
        "Thôn Mỹ Xuân xã Hòa Thịnh 6 người đang ngồi trên mái",
        "lang my xuan xa hoa thinh co 6 ng tren mai nha",
        "Cứu thon my xuan xa hoa thinh 6 ng dang ngoi tren mai",
    ),
    (
        "Nhà ở thôn 1 xã Hòa Thịnh cạnh chùa có bé 6 tháng",
        "Cứu thôn 1 xã Hòa Thịnh cạnh chùa, em bé 6 tháng đang khóc",
        "nha o thon 1 xa hoa thinh canh chua co be 6th",
        "cuu thon 1 xa hoa thinh canh chua, e be 6th dang khoc",
    ),
    (
        "Ông ngoại 79 tuổi và bà ngoại 83 tuổi ở thôn 4 xã Hòa Thịnh",
        "Cứu ông ngoại 79 tuổi thôn 4 xã Hòa Thịnh, nước vào nhà rồi",
        "ong ngoai 79t vs ba ngoai 83t o thon 4 xa hoa thinh",
        "cuu ong ngoai 79t thon 4 xa hoa thinh, nc vao nha r",
    ),
    (
        "Nhà anh K. gần cống thôn 6 xã Hòa Thịnh nước dâng cao",
        "Mọi người cứu nhà anh K. gần cống thôn 6 Hòa Thịnh gấp",
        "nha anh K. gan cong thon 6 xa hoa thinh nc dang cao",
        "mn cuu nha anh k. gan cong thon 6 hoa thinh gap",
    ),
    (
        "Bố mẹ tôi ở thôn Phú Mỹ xã Hòa Thịnh sát mương nước lớn",
        "Cứu bố mẹ ở thôn Phú Mỹ xã Hòa Thịnh sát mương không ra được",
        "bo me toi o thon phu my xa hoa thinh sat muong nc lon",
        "Cứu bo me o thon phu my xa hoa thinh sat muong ko ra dc",
    ),
    (
        "Chị dâu ở thôn 7 xã Hòa Thịnh có bầu 7 tháng bị cô lập",
        "Nhờ đội cứu chị dâu thôn 7 xã Hòa Thịnh bầu 7 tháng nước lên",
        "chi dau o thon 7 xa hoa thinh co bau 7th bi co lap",
        "nho doi cuu chi dau thon 7 xa hoa thinh bau 7th nc len",
    ),
    # 4 cặp âm tính (khác thôn / khác người cùng lứa): KHÔNG được gộp ở cả bản có dấu lẫn bản không dấu/teencode
    (
        "Nhà ở thôn 1 xã Hòa Thịnh có 4 người kẹt trên mái",
        "Nhà ở thôn 5 xã Hòa Thịnh có 4 người kẹt trên mái",
        "nha o thon 1 xa hoa thinh co 4 ng ket tren mai",
        "nha o thon 5 xa hoa thinh co 4 ng ket tren mai",
    ),
    (
        "Nhà ở thôn Mỹ Xuân xã Hòa Thịnh có bà cụ 80 tuổi",
        "Nhà ở thôn Phú Thứ xã Hòa Thịnh có bà cụ 80 tuổi",
        "nha o thon my xuan xa hoa thinh co ba cu 80t",
        "Cứu nha o thon phu thu xa hoa thinh co ba cu 80t",
    ),
    (
        "Nhà ông Tư ở thôn Mỹ Xuân xã Hòa Thịnh nước lên tới mái",
        "Nhà bà Năm ở thôn Mỹ Xuân xã Hòa Thịnh nước lên tới mái",
        "nha ong Tu o thon my xuan xa hoa thinh nc len toi mai",
        "nha ba Nam o thon my xuan xa hoa thinh nc len toi mai",
    ),
    (
        "Nhà ở thôn 2 xã Hòa Thịnh có ông cụ 80 tuổi nằm liệt",
        "Nhà ở thôn 2 xã Hòa Thịnh có ông cụ 93 tuổi nằm liệt",
        "nha o thon 2 xa hoa thinh co ong cu 80t nam liet",
        "nha o thon 2 xa hoa thinh co ong cu 93t nam liet",
    ),
]


def test_diacritics_invariance():
    assert len(_INVARIANCE_PAIRS) == 20
    mismatches: list[tuple[int, MatchKind, MatchKind]] = []
    for idx, (acc_a, acc_b, noisy_a, noisy_b) in enumerate(_INVARIANCE_PAIRS, start=1):
        d1 = _dedup()
        inc1 = _seen(d1, f"acc-{idx}-a", acc_a, contact=f"c-{idx}-1")
        k1 = d1.decide(
            _req(f"acc-{idx}-b", contact=f"c-{idx}-2", at=T0 + timedelta(minutes=10)), acc_b, [inc1]
        ).kind

        d2 = _dedup()
        inc2 = _seen(d2, f"noi-{idx}-a", noisy_a, contact=f"c-{idx}-1")
        k2 = d2.decide(
            _req(f"noi-{idx}-b", contact=f"c-{idx}-2", at=T0 + timedelta(minutes=10)), noisy_b, [inc2]
        ).kind

        if k1 != k2:
            mismatches.append((idx, k1, k2))
    assert mismatches == [], f"cặp lệch giữa có dấu và không dấu/teencode: {mismatches}"


# --- F09 US8: chia khối ứng viên (T042, T045, AC-F09-23) --------------------------------------------------------------

_PER_COMMUNE = 20


def _at_commune(rid, c, text_at=T0, *, contact=None, pin=None, commune=True):
    """Tin ở xã giả lập thứ ``c``; tâm các xã cách nhau khoảng 11 km. ``pin``: ghim chính xác (lat, lon)."""
    lat, lon = pin or (12.0 + 0.1 * (c // 10), 108.0 + 0.1 * (c % 10))
    loc = Location(
        lat=lat,
        lon=lon,
        commune_code=str(30000 + c) if commune else None,
        commune_name=f"Xã {c}" if commune else None,
        resolution=LocationResolution.TOA_DO if pin else LocationResolution.XA,
        confidence=0.9 if pin else 0.6,
        uncertainty_m=50.0 if pin else 3000.0,
    )
    return ExtractedRequest(
        report_id=rid,
        channel=Channel.ZALO,
        received_at=text_at,
        hazards=[Hazard.NUOC_DANG],
        location=loc,
        contact_ref=contact,
        extraction_confidence=0.6,
        source=ResultSource.RULES,
        model_version="t",
    )


@pytest.fixture(scope="module")
def two_thousand_open():
    d = Deduplicator(radius_m=800, window_min=180, threshold=0.55)
    incidents = []
    for i in range(2000):
        inc = new_incident(_at_commune(f"m{i}", i % 100, contact=f"pii://contact/{i}"))
        d.remember(inc.incident_id, f"nhà {i} nước ngập sâu, cần xuồng ở đội {i % 7}, còn {i % 5} người")
        incidents.append(inc)
    return d, incidents


def _best_ms(call, runs=5):
    best = float("inf")
    for _ in range(runs):
        start = time.perf_counter()
        call()
        best = min(best, (time.perf_counter() - start) * 1000)
    return best


def test_blocking_2000_open_under_50ms(two_thousand_open):
    """AC-F09-23: chỉ so với sự vụ cùng khối; ≤ 50 ms [Mục tiêu]."""
    d, incidents = two_thousand_open
    text = "nước ngập sâu trong nhà, cần xuồng gấp ở đội 3"
    in_commune = _at_commune("new", 42, contact="pii://contact/new")
    assert d.decide(in_commune, text, incidents).compared == _PER_COMMUNE
    # Chỉ có ghim, không rõ xã: khối là các sự vụ mà vùng bất định chạm tới ghim, không phải cả 2.000
    pin_only = _at_commune("pin", 0, contact="pii://contact/pin", pin=(12.401, 108.201), commune=False)
    assert d.decide(pin_only, text, incidents).compared == _PER_COMMUNE
    for req in (in_commune, pin_only):
        assert _best_ms(lambda r=req: d.decide(r, text, incidents)) <= 50


def test_blocking_keeps_every_incident_of_the_same_contact(two_thousand_open):
    """Cùng số liên lạc thì so mọi sự vụ đang mở của số đó, dù khác xã: gắn cờ, không bỏ qua."""
    d, incidents = two_thousand_open
    other_commune = _at_commune("again", 42, contact="pii://contact/7")  # sự vụ m7 ở xã thứ 7
    decision = d.decide(other_commune, "nhà bà Tư ở thôn Mỹ Xuân nước lên nhanh", incidents)
    assert decision.compared == _PER_COMMUNE + 1
    assert incidents[7].incident_id in {f.incident_id for f in decision.candidates}


def test_blocking_cannot_drop_what_has_no_place(two_thousand_open):
    """Tin chưa rõ vị trí thì không chia khối được: vẫn so với mọi sự vụ trong cửa sổ, không âm thầm bỏ qua."""
    d, incidents = two_thousand_open
    nowhere = _at_commune("nowhere", 0, contact="pii://contact/x").model_copy(
        update={"location": Location(resolution=LocationResolution.KHONG_RO, confidence=0.0)}
    )
    assert d.decide(nowhere, "nước ngập sâu, cần xuồng gấp", incidents).compared == len(incidents)
    late = nowhere.model_copy(update={"received_at": T0 + timedelta(days=30)})
    assert d.decide(late, "nước ngập sâu, cần xuồng gấp", incidents).compared == 0


# --- F09 US8: so khớp theo nghĩa (T039, T043, AC-F09-21) --------------------------------------------------------------

ROOF_A = "nước ngập tới nóc rồi"
ROOF_B = "ngập hết mái, cả nhà leo lên nóc"


class _FakeEmbedder:
    """Bộ nhúng giả lập: văn có chữ trong ``same`` về cùng một hướng, văn khác về hướng riêng."""

    model = "fake-embed"
    cloud = False

    def __init__(self, *same, error=None):
        self.same = same
        self.error = error
        self.seen = []

    def embed(self, texts):
        self.seen.extend(texts)
        if self.error:
            raise self.error
        out = []
        for t in texts:
            hit = any(s in t for s in self.same)
            out.append([1.0, 0.0, 0.0] if hit else [0.0, 1.0, 0.0])
        return out


def _semantic_pair(embedder, first=ROOF_A, second=ROOF_B, *, threshold=0.55):
    matcher = SemanticMatcher(embedder) if embedder is not None else None
    d = Deduplicator(radius_m=800, window_min=180, threshold=threshold, semantic=matcher)
    if matcher is not None:
        matcher.prepare(first)
        matcher.prepare(second)
    inc = new_incident(_req("a", contact="pii://contact/1"))
    d.remember(inc.incident_id, first)
    return d, inc, d.decide(_req("b", contact="pii://contact/2"), second, [inc])


def test_semantic_pair_reaches_border():
    """AC-F09-21: cùng hộ viết khác chữ, chỉ chung xã: phải tới vùng biên, không bị bỏ qua."""
    assert _semantic_pair(None)[2].kind == MatchKind.MOI, "ca này phải là ca mà so từ ngữ bỏ sót"
    _, inc, decision = _semantic_pair(_FakeEmbedder("nóc"))
    assert decision.kind == MatchKind.CO
    (flag,) = decision.candidates
    assert (flag.incident_id, flag.kind) == (inc.incident_id, FlagKind.VUNG_BIEN)
    assert any(re.search(r"giống nghĩa [01],\d\d \(", r) for r in flag.reasons)


def test_semantic_alone_never_merges():
    """Giống nghĩa hoàn toàn cũng chỉ gắn cờ: hai nhà cạnh nhau tả cùng cảnh ngập là chuyện thường."""
    _, _, decision = _semantic_pair(_FakeEmbedder("nóc"), threshold=0.36)
    assert decision.kind == MatchKind.CO
    assert decision.target is None


def test_semantic_never_passes_a_hard_veto():
    first, second = ROOF_A + " ở thôn Mỹ Xuân", ROOF_B + " ở thôn Cảnh Phước"
    assert _semantic_pair(_FakeEmbedder("nóc"), first, second)[2].kind == MatchKind.MOI


def test_semantic_flags_only_the_closest_incident():
    """Nhiều nhà trong xã cùng tả "ngập tới nóc": chỉ gắn cờ tới sự vụ khớp nhất, hàng cờ không ngập."""
    matcher = SemanticMatcher(_FakeEmbedder("nóc"))
    d = Deduplicator(radius_m=800, window_min=180, threshold=0.55, semantic=matcher)
    incidents = []
    for i in range(6):
        text = f"nước ngập tới nóc rồi, nhà số {i} đang chờ"
        matcher.prepare(text)
        incidents.append(new_incident(_req(f"a{i}", contact=f"pii://contact/{i}")))
        d.remember(incidents[-1].incident_id, text)
    matcher.prepare(ROOF_B)
    decision = d.decide(_req("b", contact="pii://contact/9"), ROOF_B, incidents)
    assert len(decision.candidates) == 1


def test_semantic_falls_back_to_characters_when_the_model_is_down():
    """FR-019: mô hình nhúng vắng thì so chuỗi ký tự, không chặn tin, không ném lỗi."""
    broken = _FakeEmbedder(error=RuntimeError("ollama tắt"))
    matcher = SemanticMatcher(broken)
    assert matcher.prepare(ROOF_A) is False
    same = matcher.similarity(matcher.signature("nuoc ngap toi noc roi"), matcher.signature(ROOF_A))
    assert same.source == "chuoi"
    assert same.score == 1.0  # không phạt tin không dấu
    unrelated = matcher.similarity(matcher.signature("xin ít gạo và thuốc men"), matcher.signature(ROOF_A))
    assert unrelated.score == 0.0
    assert _semantic_pair(broken)[2].kind in {MatchKind.MOI, MatchKind.CO}


def test_semantic_vectors_are_cached_masked_and_never_computed_while_deciding():
    """Bộ đệm theo mã băm văn bản đã che; ``decide`` chạy dưới khóa kho nên không được gọi mô hình."""
    embedder = _FakeEmbedder("nóc")
    d, inc, _ = _semantic_pair(embedder, ROOF_A + ", nhà bà Nguyễn Thị Năm")
    assert not any("Nguyễn Thị Năm" in t for t in embedder.seen)
    calls = len(embedder.seen)
    d.semantic.prepare(ROOF_B)
    d.decide(_req("c", contact="pii://contact/3"), "tin chưa được nhúng trước, nước ngập lên nóc", [inc])
    assert len(embedder.seen) == calls


def test_embedder_off_this_machine_is_refused():
    """AG6, AG7: văn bản không rời máy để lấy vector."""
    remote = _FakeEmbedder("nóc")
    remote.cloud = True
    matcher = SemanticMatcher(remote)
    assert matcher.prepare(ROOF_A) is False
    assert remote.seen == []


def test_ollama_embedder_speaks_the_embed_api_and_knows_when_it_leaves_the_machine(monkeypatch):
    posts: list[tuple[str, dict]] = []

    def post(url, *, json, timeout):
        posts.append((url, json))
        body = {
            "embeddings": [[1.0, 0.0] for _ in json.get("input", [])]
        }  # /api/show: không phải mô hình đám mây
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    local = OllamaEmbedder("http://127.0.0.1:11434", "bge-m3", 3.0)
    assert local.cloud is False
    assert SemanticMatcher(local).prepare(ROOF_A) is True
    ((url, body),) = [p for p in posts if p[0].endswith("/api/embed")]
    assert url == "http://127.0.0.1:11434/api/embed"
    assert body["model"] == "bge-m3"
    assert OllamaEmbedder("http://10.0.0.5:11434", "bge-m3", 3.0).cloud is True
