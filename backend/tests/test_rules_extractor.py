import pytest

from cuunan.domain.enums import Hazard, SenderKind, Vulnerable, WaterTrend
from cuunan.extraction.rules import analyse


@pytest.mark.parametrize(
    ("text", "hazard"),
    [
        ("nước lên tới mái rồi", Hazard.NUOC_DANG),
        ("ca nha dang mac ket tren gac", Hazard.MAC_KET),
        ("sạt lở đất sau nhà", Hazard.SAT_LO),
        ("vo oi roi sap sinh", Hazard.CAP_CUU_Y_TE),
        ("het do an 2 ngay roi", Hazard.THIEU_NHU_YEU_PHAM),
    ],
)
def test_hazards(text, hazard):
    assert hazard in analyse(text).hazards


def test_unknown_hazard_defaults_to_khac():
    assert analyse("alo alo").hazards == [Hazard.KHAC]


@pytest.mark.parametrize(
    ("text", "group"),
    [
        ("co em be 1 thang ruoi", Vulnerable.TRE_SO_SINH),
        ("chau nho 2 thang tuoi", Vulnerable.TRE_SO_SINH),
        ("ba noi em 85 tuoi", Vulnerable.NGUOI_GIA),
        ("ông bị liệt giường", Vulnerable.NAM_LIET),
        ("chi dau co bau 8 thang", Vulnerable.THAI_PHU),
        ("co 3 chau nho", Vulnerable.TRE_EM),
        ("bac bi tieu duong het thuoc", Vulnerable.BENH_NEN),
    ],
)
def test_vulnerable_groups(text, group):
    assert group in analyse(text).vulnerable


def test_newborn_supersedes_child():
    v = analyse("co em be 2 thang tuoi").vulnerable
    assert Vulnerable.TRE_SO_SINH in v
    assert Vulnerable.TRE_EM not in v


@pytest.mark.parametrize(
    ("text", "n"), [("nha co 5 nguoi", 5), ("gia dinh 7 nhan khau", 7), ("ba nguoi dang ket", 3)]
)
def test_people_count(text, n):
    assert analyse(text).people_count == n


@pytest.mark.parametrize(
    ("text", "trend"),
    [
        ("nuoc van len nhanh", WaterTrend.DANG_LEN),
        ("nuoc dang rut roi", WaterTrend.DANG_RUT),
        ("alo", WaterTrend.KHONG_RO),
    ],
)
def test_water_trend(text, trend):
    assert analyse(text).water_trend == trend


def test_relative_reporting_from_afar():
    f = analyse("Nhà ba mẹ em ở Hòa Thịnh, em ở Sài Gòn không liên lạc được")
    assert f.sender_kind == SenderKind.NGUOI_THAN
    assert f.reporter_is_victim is False


def test_victim_low_battery():
    f = analyse("cuu chung toi voi, dang o tren mai, pin con 5%")
    assert f.reporter_is_victim is True


def test_already_safe_message():
    assert analyse("nha ba H. da duoc cuu roi, mn dung share nua nhe").says_already_safe


def test_diacritics_do_not_change_findings():
    a = analyse("Cứu với, nước lên tới nóc, có bà già 85 tuổi nằm liệt")
    b = analyse("cuu voi, nuoc len toi noc, co ba gia 85 tuoi nam liet")
    assert (a.hazards, a.vulnerable, a.water_trend) == (b.hazards, b.vulnerable, b.water_trend)
