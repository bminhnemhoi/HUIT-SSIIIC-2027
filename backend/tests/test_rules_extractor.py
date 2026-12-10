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


# ---- lỗi thật tìm thấy khi chạy kịch bản S1 (giữ để không tái phát)


def test_doi_team_is_not_hunger():
    """ "đội cứu hộ" và "đói" cùng dạng gấp "doi"."""
    assert Hazard.THIEU_NHU_YEU_PHAM not in analyse("Xin đội cứu hộ kiểm tra giúp nhà mẹ tôi").hazards
    assert Hazard.THIEU_NHU_YEU_PHAM in analyse("cả nhà đói và lạnh lắm rồi").hazards


def test_midwife_is_not_blind():
    assert Vulnerable.KHUYET_TAT not in analyse("có bà mụ hàng xóm đỡ đẻ").vulnerable


def test_negated_injury_is_not_medical_emergency():
    assert Hazard.CAP_CUU_Y_TE not in analyse("Đã sơ tán hết, không ai bị thương").hazards
    assert Hazard.CAP_CUU_Y_TE not in analyse("Chưa ghi nhận người bị thương").hazards


def test_hypothetical_labour_is_not_emergency():
    assert Hazard.CAP_CUU_Y_TE not in analyse("Lỡ đêm nay chị chuyển dạ thì đưa đi đâu").hazards
    assert Hazard.CAP_CUU_Y_TE in analyse("vợ tui đau bụng sanh rồi, nước lên tới giường").hazards


def test_river_rising_with_words_between():
    f = analyse("Nước sông Ba lên nhanh quá bà con ơi, vô tới nửa nhà rồi")
    assert Hazard.NUOC_DANG in f.hazards
    assert f.water_trend == WaterTrend.DANG_LEN


def test_attic_refuge_is_not_trapped_but_roof_is():
    assert Hazard.MAC_KET not in analyse("cả nhà đã lên gác, nước đứng rồi").hazards
    assert Hazard.MAC_KET in analyse("nhà tui ngập tới mái rồi, có con nhỏ").hazards
    assert Hazard.MAC_KET in analyse("anh tôi bị nước cuốn, đang bám cây gần cống").hazards


def test_house_collapse_and_road_landslide():
    assert Hazard.SAT_LO in analyse("vách nhà tui bắt đầu sụp 1 bên rồi").hazards
    assert Hazard.SAT_LO not in analyse("đường ra quốc lộ bị sạt lở đường, cô lập").hazards


def test_postpartum_bleeding_is_medical_and_newborn():
    f = analyse("chị đã sanh ở nhà lúc gần sáng, giờ chị ra máu nhiều, mặt tái")
    assert Hazard.CAP_CUU_Y_TE in f.hazards
    assert Vulnerable.TRE_SO_SINH in f.vulnerable


def test_chronic_stroke_is_condition_not_emergency():
    f = analyse("chú bị tai biến nằm một chỗ 3 năm nay")
    assert Hazard.CAP_CUU_Y_TE not in f.hazards
    assert Vulnerable.BENH_NEN in f.vulnerable


def test_contact_lost_and_reshare_flags():
    assert analyse("Từ tối qua tới giờ không liên lạc được với mẹ").contact_lost
    assert analyse("gọi hoài không ai bắt máy").contact_lost
    assert analyse("Mọi người xem video này nè, share mạnh để đội cứu hộ thấy").is_reshare
    assert not analyse("Nhà tui ở thôn 2 nước lên").is_reshare


def test_self_reported_safe_after_evacuation():
    assert analyse("Bốn người nhà tui đã lên nhà văn hóa thôn ở, ổn rồi").says_already_safe
    assert analyse("nhà có 4 người, ai cũng khỏe").says_already_safe
    assert not analyse("Tạm thời an toàn nhưng nước vẫn lên chậm").says_already_safe


# --- F06 T003 (AC-F06-05): tuổi và tháng viết tắt cho luật tính mạng của F11 đủ dữ kiện.
@pytest.mark.parametrize(
    "text",
    [
        "nha co ong 80t, nuoc dang len nhanh",
        "nha co ong 80 t, nuoc dang len nhanh",
        "nha co ong 80tuoi, nuoc dang len nhanh",
    ],
)
def test_elderly_from_age_abbreviation(text):
    f = analyse(text)
    assert Vulnerable.NGUOI_GIA in f.vulnerable
    assert f.water_trend == WaterTrend.DANG_LEN


def test_newborn_from_month_abbreviation():
    v = analyse("be 2th, nuoc ngap toi giuong").vulnerable
    assert Vulnerable.TRE_SO_SINH in v
    assert Vulnerable.TRE_EM not in v


# --- F06 T004 (AC-F06-07): thiếu người là thiếu chỗ trên ghe.
@pytest.mark.parametrize(
    ("text", "n"),
    [
        ("nha co muoi hai nguoi ket tren mai", 12),
        ("hai muoi nguoi o nha van hoa thon", 20),
        ("hai muoi mot nguoi dang cho cuu", 21),
        ("vai chuc nguoi o nha van hoa", None),
        ("ba nguoi dang ket", 3),
        ("ba ngoai dang ket tren mai", None),
    ],
)
def test_compound_number_words_count(text, n):
    assert analyse(text).people_count == n
