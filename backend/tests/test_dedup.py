from datetime import timedelta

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


def test_same_contact_always_merges():
    d = _dedup()
    inc = new_incident(_req("a", contact="pii://contact/x"))
    d.remember(inc.incident_id, "nuoc len")
    m = d.best_match(_req("b", contact="pii://contact/x", commune="99999"), "hoan toan khac", [inc])
    assert m is not None
    assert m.score == 1.0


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
