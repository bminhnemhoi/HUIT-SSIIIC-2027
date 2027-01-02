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


# --- F06 T011 (AC-F06-09): nhiễu thực địa (dấu tổ hợp NFD, ký tự vô hình, emoji, toàn chữ hoa).
def test_noisy_input_gives_same_findings():
    import unicodedata

    clean_text = "Cứu với, nhà có 4 người, bà ngoại 80 tuổi nằm liệt, nước đang lên tới mái"
    clean = analyse(clean_text)
    variants = [
        unicodedata.normalize("NFD", clean_text),
        "Cứu\u200b với, nhà có 4 ng\u2060ười, bà ng\ufeffoại 80 tuổi nằm l\u00adiệt, nước đang lên tới m\u200bái",
        f"🆘🌊 {clean_text} 🙏",
        clean_text.upper(),
    ]
    for noisy in variants:
        got = analyse(noisy)
        assert (got.hazards, got.vulnerable, got.water_trend, got.people_count) == (
            clean.hazards,
            clean.vulnerable,
            clean.water_trend,
            clean.people_count,
        )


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
    assert analyse("share gap: 3 nguoi tren mai nha o Hoa Thinh, nuoc dang len").is_reshare  # AC-F24-08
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


# ---- lỗi thật tìm thấy khi dò thử tin gõ trực tiếp (10/12/2026), giữ để không tái phát


@pytest.mark.parametrize(
    "text",
    [
        "Hàng xóm đã an toàn nhưng nhà tôi còn 3 người trên mái, nước vẫn lên, xã Hòa Thịnh",
        "Mẹ tôi đã được cứu rồi, nhưng bố tôi vẫn còn kẹt trong nhà ở thôn Mỹ Xuân, Hòa Thịnh",
        "Nhà đã an toàn nhưng bà tôi khó thở cần cấp cứu, xã Hòa Thịnh",
        "da dua ba ra nha van hoa roi, rieng ong con ket tren mai",
    ],
)
def test_danger_after_a_contrast_marker_is_not_a_safe_report(text):
    """Vế sau "nhưng"/"riêng" còn nguy hiểm: không phải tin "đã an toàn", nhưng vẫn giữ dấu cho người trực thấy."""
    f = analyse(text)
    assert not f.says_already_safe
    assert f.partly_safe


@pytest.mark.parametrize(
    "text",
    [
        "Mẹ tôi đã được cứu rồi, còn bố tôi vẫn kẹt trong nhà, nước lên tới cổ, thôn Mỹ Xuân, Hòa Thịnh",
        "Mẹ tôi đã được cứu rồi. Bố tôi vẫn kẹt trong nhà, nước lên tới cổ, thôn Mỹ Xuân, Hòa Thịnh",
        "Hàng xóm đã an toàn, mà nhà tôi còn 3 người trên mái, nước vẫn lên, xã Hòa Thịnh",
        "Hàng xóm đã an toàn hết rồi, tuy vậy nhà tôi còn 3 người kẹt trên mái, xã Hòa Thịnh",
        "Vợ con tôi đã được đưa ra điểm sơ tán, chỉ còn ông nội 85 tuổi bị liệt nằm ở nhà, nước đang lên",
        "Mẹ tôi đã được cứu rồi, bố tôi thì vẫn còn kẹt trên mái, xã Hòa Thịnh",
        "Vợ con tôi đã lên nhà văn hóa. Ông nội bị liệt nằm ở nhà, nước ngập nửa nhà",
        # 24/12: vế nguy hiểm đứng trước nhưng nói rõ là người khác và "vẫn" còn kẹt
        "Bố tôi vẫn kẹt trên mái, mẹ tôi đã được cứu rồi, xã Hòa Thịnh",
    ],
)
def test_danger_stated_after_the_safe_clause_is_not_a_safe_report(text):
    """Câu sau hoặc vế sau từ nối ("còn", "mà", "thì", "tuy vậy", "chỉ còn") vẫn báo nguy hiểm: người đó chưa an toàn."""
    f = analyse(text)
    assert not f.says_already_safe
    assert f.partly_safe


@pytest.mark.parametrize(
    "text",
    [
        "Nhà tôi kẹt trên mái nhưng giờ đã an toàn rồi, xã Hòa Thịnh",
        "Nhà tôi đã an toàn rồi, những người kẹt trên mái hôm qua cũng đã được cứu hết, xã Hòa Thịnh",
    ],
)
def test_life_danger_before_the_safe_clause_is_still_marked(text):
    """Thứ tự câu không đủ để biết ai còn kẹt: giữ cờ "đã an toàn" nhưng đánh dấu để người trực gọi lại, không tự P3."""
    f = analyse(text)
    assert f.says_already_safe
    assert f.partly_safe


@pytest.mark.parametrize(
    "text",
    [
        "Nhà tôi đã an toàn rồi, nước rút rồi, cảm ơn mọi người",
        "Nước vẫn lên nhưng cả nhà đã lên nhà văn hóa, ổn rồi",
        # S1-0015: "nếu nước lên tiếp" là giả định, không phải nước đang lên
        "Xã Hòa Thắng: nhà tôi 3 người, nước vào nhà khoảng 1m2, đã kê đồ lên cao, mọi người đều khỏe. Hiện nước "
        "đứng, chưa cần cứu, nhờ ghi nhận để nếu nước lên tiếp thì có người hỗ trợ.",
        # S1-0046: câu hỏi của tổng đài viên không phải lời báo bị thương
        "NG: Tui ở xã An Hiệp, ghe tui bị nước cuốn mất rồi, nhà ngập. Bốn người nhà tui đã lên nhà văn hóa thôn ở, "
        "ổn rồi.\nTĐV: Có ai bị thương hay cần cấp cứu không?\nNG: Không, chỉ xin báo xã ghi tên để nhận gạo.",
    ],
)
def test_safe_report_without_a_life_danger_stays_safe(text):
    f = analyse(text)
    assert f.says_already_safe
    assert not f.partly_safe


def test_yes_no_question_about_injuries_is_not_an_injury():
    assert Hazard.CAP_CUU_Y_TE not in analyse("TĐV: Có ai bị thương hay cần cấp cứu không?").hazards
    assert Hazard.CAP_CUU_Y_TE in analyse("Có ai bị thương nặng, cần cấp cứu gấp").hazards


@pytest.mark.parametrize(
    ("text", "hazard"),
    [
        ("Cứu! có đứa nhỏ bị đuối nước ở xóm Bàu", Hazard.CAP_CUU_Y_TE),
        ("Nghe nói bên xã Hòa Mỹ có người chết đuối", Hazard.CAP_CUU_Y_TE),
        ("co dua nho bi duoi nuoc o xom Bau, xa Hoa Thinh", Hazard.CAP_CUU_Y_TE),
        ("co nguoi chet duoi o cau Hoa Thinh", Hazard.CAP_CUU_Y_TE),
        ("Ông tôi đi lùa bò bị chết đuối ở khúc sông", Hazard.CAP_CUU_Y_TE),
        ("thằng bé bị sặc nước, tím tái", Hazard.CAP_CUU_Y_TE),
        ("Ông tôi bị lũ cuốn trôi từ chiều, chưa tìm thấy", Hazard.MAC_KET),
        ("có người bị nước cuốn trôi ở cầu", Hazard.MAC_KET),
        ("thằng em tôi đi bắt cá, giờ mất tích", Hazard.MAC_KET),
        ("Thằng bé nhà tôi bị nước cuốn đi rồi, xã Hòa Thịnh", Hazard.MAC_KET),
        ("ba me toi bi nuoc cuon troi", Hazard.MAC_KET),
        ("2 người mất tích ở thôn 3", Hazard.MAC_KET),
        ("Hàng xóm tôi mất tích từ tối qua", Hazard.MAC_KET),
        ("Bé đi theo mẹ ra đồng, đến giờ vẫn chưa tìm thấy", Hazard.MAC_KET),
        ("chưa tìm thấy cháu bé", Hazard.MAC_KET),
        ("my son is missing since the flood", Hazard.MAC_KET),
        ("two people missing near the bridge", Hazard.MAC_KET),
        ("nha sap roi ong ba toi bi de", Hazard.MAC_KET),
    ],
)
def test_drowning_and_people_swept_away(text, hazard):
    assert hazard in analyse(text).hazards


@pytest.mark.parametrize(
    "text",
    [
        "ghe tui bị nước cuốn mất rồi, nhà ngập",  # S1-0046: chiếc ghe, không phải người
        "con bò bị nước cuốn trôi rồi",
        "xe của em bị nước cuốn mất",
        "nước cuồn cuộn quanh nhà",
        # "bà con" là bà con lối xóm; "nhà chị/anh" là chủ sở hữu, không phải người bị cuốn
        "Hoa màu của bà con bị lũ cuốn trôi hết, xã Hòa Thịnh",
        "Đồ đạc nhà chị bị nước cuốn trôi hết, xã Hòa Thịnh",
        "Chuồng heo nhà anh bị nước cuốn mất rồi, xã Hòa Thịnh",
        # mất tích, chưa tìm thấy, bị để, missing phải nói về người
        "Con chó nhà tôi mất tích từ sáng, nhà ngập nửa mét, xã Hòa Thịnh",
        "Tôi chưa tìm thấy chỗ bán gạo, đường ngập, xã Hòa Thịnh",
        "Em chưa tìm thấy chỗ mua gạo",
        "Xe máy bị để lại ngoài sân, nước đang lên, xã Hòa Thịnh",
        "The street is flooded, I am missing my phone charger, Hoa Thinh",
    ],
)
def test_things_swept_away_are_not_people_trapped(text):
    assert Hazard.MAC_KET not in analyse(text).hazards


def test_no_one_drowned_is_not_an_emergency():
    assert Hazard.CAP_CUU_Y_TE not in analyse("May quá không ai bị đuối nước, chỉ ướt hết đồ").hazards
    assert Hazard.CAP_CUU_Y_TE not in analyse("may qua khong ai bi duoi nuoc").hazards


@pytest.mark.parametrize(
    "text",
    [
        # "dưới nước" và "đuối nước" cùng dạng gấp "duoi nuoc"; "chết dưới" và "chết đuối" cùng "chet duoi"
        "Lúa nhà tôi ngâm dưới nước 3 ngày rồi, xin hỗ trợ giống, xã Hòa Thịnh",
        "Nhà tôi ở dưới nước sông Ba khoảng 200m, nước chưa vào nhà, xã Hòa Thịnh",
        "Cá trong ao chết dưới đáy hết, nước ngập, xã Hòa Thịnh",
        "lua ngam duoi nuoc 3 ngay roi",
        # vật nuôi chết đuối không phải người cần cấp cứu
        "Gà vịt nhà tôi chết đuối hết rồi, xã Hòa Thịnh",
        "Mấy con heo chết đuối hết, chuồng ngập",
        "con heo nha toi chet duoi het roi",
    ],
)
def test_under_water_or_drowned_livestock_is_not_a_drowning(text):
    assert Hazard.CAP_CUU_Y_TE not in analyse(text).hazards


@pytest.mark.parametrize(
    ("text", "hazards"),
    [
        # người rơi xuống nước: nguy cơ đuối nước
        ("Có đứa nhỏ té xuống sông, xã Hòa Thịnh", {Hazard.CAP_CUU_Y_TE}),
        ("Con tôi rơi xuống dòng nước lũ, chưa thấy đâu, xã Hòa Thịnh", {Hazard.CAP_CUU_Y_TE}),
        ("ong toi bi te xuong muong", {Hazard.CAP_CUU_Y_TE}),
        # người bị cuốn trôi là đang ở trong dòng nước
        ("Ông tôi bị cuốn trôi theo dòng lũ, xã Hòa Thịnh", {Hazard.MAC_KET, Hazard.NUOC_DANG}),
        ("lũ cuốn trôi ông tôi rồi", {Hazard.MAC_KET, Hazard.NUOC_DANG}),
        # người bị đè: kẹt dưới vật sập đổ
        ("Cây đổ đè lên ông tôi, không ra được, xã Hòa Thịnh", {Hazard.MAC_KET, Hazard.SAT_LO}),
        ("bà tôi bị đè dưới đống gạch", {Hazard.MAC_KET, Hazard.SAT_LO}),
    ],
)
def test_paraphrased_falls_sweeps_and_crushes(text, hazards):
    assert hazards <= set(analyse(text).hazards)


@pytest.mark.parametrize(
    ("text", "hazard"),
    [
        ("Cái xe máy rớt xuống mương rồi", Hazard.CAP_CUU_Y_TE),
        ("Con bò té xuống mương", Hazard.CAP_CUU_Y_TE),
        ("xe của em rớt xuống mương", Hazard.CAP_CUU_Y_TE),
        ("lũ cuốn trôi nhà cửa, xã Hòa Thịnh", Hazard.MAC_KET),
        ("Hoa màu bị cuốn trôi hết", Hazard.MAC_KET),
        ("Cây đổ đè lên chiếc xe máy", Hazard.MAC_KET),
        ("bà mụ đỡ đẻ chị tôi", Hazard.SAT_LO),
    ],
)
def test_things_falling_or_swept_are_not_people(text, hazard):
    assert hazard not in analyse(text).hazards


@pytest.mark.parametrize(
    ("text", "hazards"),
    [
        ("Nhà tôi bị sập, 2 người bị kẹt bên trong", {Hazard.SAT_LO, Hazard.MAC_KET}),
        ("Nhà sập rồi, ông bà tôi bị đè", {Hazard.SAT_LO, Hazard.MAC_KET}),
        ("tường nhà đã đổ, cả nhà chạy ra rồi", {Hazard.SAT_LO}),
        ("bé bị vùi dưới đất đá", {Hazard.MAC_KET}),
        (
            "Nhà tôi sập hoàn toàn, 2 người bị kẹt bên trong, thôn 1 xã Sơn Thành",
            {Hazard.SAT_LO, Hazard.MAC_KET},
        ),
        ("tường nhà bị đổ, ông tôi bị thương", {Hazard.SAT_LO}),
        ("nha toi bi sap, 2 nguoi bi ket ben trong", {Hazard.SAT_LO, Hazard.MAC_KET}),
        ("nha da sap, 2 nguoi bi ket ben trong", {Hazard.SAT_LO, Hazard.MAC_KET}),
        ("nha sap r, co nguoi ben trong", {Hazard.SAT_LO}),
        # S1-0070: tường nứt, sợ sập (như "nứt tường" đảo thứ tự)
        (
            "Khu phố 4 La Hai: nước rút nhưng tường nhà bị nứt toác, sợ sập. Nhà có tui 75 tuổi",
            {Hazard.SAT_LO},
        ),
    ],
)
def test_collapsed_house_and_people_pinned(text, hazards):
    assert hazards <= set(analyse(text).hazards)


@pytest.mark.parametrize(
    "text",
    [
        "nhà sắp ngập tới nơi rồi",
        "nha da sap ngap roi",
        "nhà tôi đã đỡ hơn rồi",
        # "sắp hết", "đồ nhà", "bị dơ", "đổ bê tông" không phải nhà sập
        "Nhà tôi sắp hết gạo rồi, 4 người, xã Hòa Thịnh",
        "Đồ nhà tôi ướt hết, nhà 4 người, xã Hòa Thịnh",
        "Nhà tôi 4 người, tường nhà bị dơ hết vì bùn, xã Hòa Thịnh",
        "Mái nhà tôi đã đổ bê tông, 5 người trú trên tầng 2, xã Hòa Thịnh",
        "nha da sap het gao roi",
    ],
)
def test_about_to_flood_is_not_a_collapse(text):
    """ "sắp" và "sập" cùng dạng gấp "sap"; "đỡ", "đồ", "dơ" và "đổ" cùng "do"."""
    assert Hazard.SAT_LO not in analyse(text).hazards


@pytest.mark.parametrize(
    "text",
    [
        "Nước lên tới cổ rồi, nhà tôi 2 người",
        "Nước ngập tới ngực rồi, nhà có 3 đứa nhỏ",
        "nc ngap toi nguc r",
        "nước ngập quá đầu người",
        "Nước cao tới cổ rồi, nhà tôi 2 người, xã Hòa Thịnh",
        "nước sâu quá đầu, không lội ra được",
        "nước lên tới cổ bà con ơi",
    ],
)
def test_chest_neck_or_head_deep_water_means_people_cannot_walk_out(text):
    f = analyse(text)
    assert Hazard.MAC_KET in f.hazards
    assert Hazard.NUOC_DANG in f.hazards


@pytest.mark.parametrize(
    "text",
    [
        "nuoc len toi co 2 nguoi",  # không dấu: "tới cổ" hay "tôi có" thì không phân định được
        "nước ngang bụng, cả nhà đã lên gác",
        "chạy đến đầu thôn thì nước ngập",
        # "đầu gối", "cổ chân", "đầu ngõ": từ ghép, không phải ngập tới cổ hay quá đầu
        "Nước lên tới đầu gối rồi, nhà tôi ở xã Hòa Thịnh, cần ít mì tôm",
        "Nước ngập đến cổ chân thôi, xã Hòa Thịnh",
        "Nước đã lên tới đầu ngõ, xã Hòa Thịnh, nhà tôi chưa bị gì",
        "Nước ngập quá đầu gối, xã Hòa Thịnh",
        "nước ngập tới cổ tay",
    ],
)
def test_ambiguous_or_shallow_depth_is_not_trapped(text):
    assert Hazard.MAC_KET not in analyse(text).hazards


@pytest.mark.parametrize("text", ["Nhà có bà bầu, nước vào nhà", "chị tôi đang có thai", "vợ đang bầu bí"])
def test_colloquial_pregnancy(text):
    assert Vulnerable.THAI_PHU in analyse(text).vulnerable


def test_pregnant_with_stomach_pain_is_a_medical_emergency():
    assert Hazard.CAP_CUU_Y_TE in analyse("Nhà có bà bầu, nước vào nhà, bà bầu đau bụng quá").hazards
    assert Hazard.CAP_CUU_Y_TE not in analyse("Nhà có bà bầu, không đau bụng gì, nước vào nhà").hazards
    assert Hazard.CAP_CUU_Y_TE not in analyse("thằng nhỏ đau bụng vì ăn đồ lạnh").hazards


@pytest.mark.parametrize("text", ["nc dang len nhanh, nha co ong 85t", "bà ngoại 90t ở một mình"])
def test_age_abbreviation_with_t(text):
    assert Vulnerable.NGUOI_GIA in analyse(text).vulnerable


@pytest.mark.parametrize(
    "text",
    [
        "cứu với Hòa Thịnh",
        "cuuu vs",
        "SOS",
        "khẩn cấp, nước vào nhà",
        "help",
        "ai cứu nhà tôi với",
        "Giúp tôi với, xã Hòa Thịnh",
        "giup e voi",
        "Làm ơn gọi đội cứu hộ tới giúp, xã Hòa Thịnh",
        "goi cuu ho giup toi",
    ],
)
def test_cry_for_help(text):
    assert analyse(text).asks_for_help


@pytest.mark.parametrize(
    "text",
    [
        "Xin ít thuốc hạ sốt cho cháu, không gấp lắm",
        "cần cứu trợ gạo và nước uống",
        "bà đã được cứu rồi",
        "không cần cứu nữa, cảm ơn",
        "đội cứu hộ đã tới thôn 3",
        "alo",
        "Mọi người share giúp với",
        "Đừng gọi tổng đài cứu hộ, liên hệ ban chỉ huy xã",
        "không cần gọi cứu hộ nữa",
        # "cựu", "cửu", "cừu", "cưu" cùng dạng gấp "cuu" với "cứu"
        "Hôm nay hội cựu chiến binh xã Hòa Thịnh đi phát gạo",
        "Cừu nhà tôi chạy mất rồi",
        "Nhà văn hóa cưu mang 30 người",
    ],
)
def test_not_a_cry_for_help(text):
    assert not analyse(text).asks_for_help


def test_english_emergency_vocabulary():
    f = analyse("help we are trapped on the roof, water rising fast, 3 people, Hoa Thinh")
    assert {Hazard.MAC_KET, Hazard.NUOC_DANG} <= set(f.hazards)
    assert f.water_trend == WaterTrend.DANG_LEN
    assert f.people_count == 3
    assert f.asks_for_help
    assert Hazard.CAP_CUU_Y_TE in analyse("My father is badly injured and bleeding").hazards
    assert Hazard.CAP_CUU_Y_TE in analyse("my son is not breathing").hazards
    assert Vulnerable.TRE_SO_SINH in analyse("we have a newborn").vulnerable
    assert Vulnerable.NGUOI_GIA in analyse("my grandmother is stuck").vulnerable
    assert Vulnerable.THAI_PHU in analyse("my wife is pregnant").vulnerable
    assert Vulnerable.KHUYET_TAT in analyse("my brother uses a wheelchair").vulnerable


def test_zero_width_characters_do_not_hide_hazards():
    f = analyse("k\u200bẹt trên m\u200bái, nước lên, xã Hòa Thịnh")
    assert {Hazard.MAC_KET, Hazard.NUOC_DANG} <= set(f.hazards)


# F06, ba ca lỗi đã biết ngày 17/12: câu nói tới mái nhà mà không ai đang ở trên đó không làm ra "mắc kẹt".
@pytest.mark.parametrize(
    "text",
    [
        "Nhà tôi ở thôn 3 xã Hòa Thịnh nước ngập sân, chưa phải lên mái, không ai bị kẹt",
        "neu dem nay nuoc len toi mai thi goi so nao vay, nha o thon 3 xa Hoa Thinh",
        "Hồi năm ngoái nước lên tới mái nhà ở Hòa Thịnh, năm nay mong đừng vậy",
        "nuoc chua toi mai, ca nha van o duoi",
    ],
    ids=["chua-phai-len-mai", "gia-dinh", "nam-ngoai", "chua-toi-mai"],
)
def test_roof_mentioned_but_nobody_on_it(text):
    assert Hazard.MAC_KET not in analyse(text).hazards


# Chốt chặn của cùng lần sửa: các câu này vẫn là người đang kẹt, không được mất "mắc kẹt".
@pytest.mark.parametrize(
    "text",
    [
        "nam ngoai lut roi nay lai ngap toi mai cuu voi",
        "neu khong ai cuu thi ca nha tren mai chet mat",
        "nuoc len khong len mai duoc ong ba gia",
        "khong ai giup dang tren mai",
        "Nhà tôi nước chưa tới mái nhưng ông 85 tuổi bị kẹt trong nhà",
        "giống năm ngoái, nước lên tới mái rồi, cả nhà đang trên mái",
    ],
)
def test_people_on_the_roof_stay_trapped(text):
    assert Hazard.MAC_KET in analyse(text).hazards


def test_grouped_patterns_match_like_the_plain_alternation():
    """``_rx`` hỏi ranh giới từ một lần cho cả nhóm; nhóm có nhánh không bắt đầu ở ranh giới từ thì phải giữ nguyên nghĩa."""
    import re

    from cuunan.extraction.rules import _rx

    groups = [
        (r"\bket\b", r"(?<!khong )\bsap (nha|cau)\b"),
        (r"\bket\b|xe", r"\bsap\b"),  # nhánh "xe" khớp được giữa từ
        (r"oxy", r"\bket\b"),
        (r"\bmay [a|b]\b",),
    ]
    texts = [
        "bi ket",
        "biket xe",
        "taxe",
        "khong sap nha",
        "sap nha",
        "bioxy",
        "may a",
        "may | b",
        "may b ket",
    ]
    for patterns in groups:
        plain = re.compile("|".join(f"(?:{p})" for p in patterns))
        for text in texts:
            assert [m.span() for m in _rx(*patterns).finditer(text)] == [
                m.span() for m in plain.finditer(text)
            ]


def _texts_about_danger() -> list[str]:
    """Mọi câu trong các bài kiểm thử về mức khẩn và bộ quy tắc: đủ cách nói của từng mẫu."""
    import re
    from pathlib import Path

    here = Path(__file__).parent
    files = ("test_priority_meaning.py", "test_rules_extractor.py", "test_life_safety_rules.py")
    found = [
        t
        for name in files
        if (here / name).exists()
        for t in re.findall(r'"([^"\n]{8,})"', (here / name).read_text(encoding="utf-8"))
    ]
    assert len(found) > 300
    # mỗi từ khóa của ``_DRIFT_WORD`` đứng một mình trong một câu
    return [
        *found,
        "ông tôi bị trôi",
        "em bé trôi ra sông",
        "bà ngoại bị cuốn",
        "chú em bị nước kéo xuống",
        "chị ấy bị lũ hút xuống",
        "con em bị nước đẩy ra",
        "thằng em bị nước đánh ra",
        "hai cháu mất tích",
        "không thấy con tôi đâu",
        "chưa thấy ba em về",
        "tìm không ra mẹ",
    ]


def test_cheap_word_checks_never_hide_a_heavy_pattern():
    """``_LIFE_WORD`` và ``_DRIFT_WORD`` chỉ để khỏi dò mẫu nặng: mẫu nào khớp thì từ khóa cũng phải có trong câu."""
    from cuunan.extraction import closed, life_threat, rules
    from cuunan.nlp.normalize import normalize_for_match

    said = drifted = finished = 0
    for text in _texts_about_danger():
        t = normalize_for_match(text)
        if any(
            rx.search(t)
            for rx in (
                life_threat._THREAT,
                life_threat._DEAD,
                life_threat._MENTION,
                life_threat._HARDSHIP,
                life_threat._FIGURE,
            )
        ):
            said += 1
            assert life_threat._LIFE_WORD.search(t), text
        if rules._DRIFTED.search(t) or rules._CARRIED_OFF.search(t):
            drifted += 1
            assert rules._DRIFT_WORD.search(t), text
        if closed._OVER.search(t) or closed._DONE_TOPIC.search(t):
            finished += 1
            assert closed._MAYBE_OVER.search(t), text
    assert min(said, drifted, finished) >= 5  # bộ câu có đủ các ca này, bài không rỗng


def test_folded_texts_are_remembered_only_inside_one_reading():
    """Gấp mỗi đoạn một lần trong một lần đọc tin, rồi bỏ hết: không giữ nội dung tin của dân trong tiến trình."""
    from cuunan.nlp import normalize

    text = "Ba em 80t kẹt trên mái, nc lên"
    plain = normalize.normalize_for_match(text)
    with normalize.folding_each_text_once():
        assert normalize.normalize_for_match(text) == normalize.normalize_for_match(text) == plain
        assert normalize._FOLDED.get() == {text: plain}
        with normalize.folding_each_text_once():
            assert normalize._FOLDED.get() == {text: plain}
        assert normalize._FOLDED.get() == {text: plain}
    assert normalize._FOLDED.get() is None
    analyse(text)
    assert normalize._FOLDED.get() is None
