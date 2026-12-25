"""Cách nói báo nguy hiểm tính mạng mà bộ quy tắc từng bỏ sót (đo trên S3, tập được phép dùng để chỉnh).

Mỗi nhóm có câu phải bắt và câu bẫy cùng dạng gấp hoặc cùng từ nhưng không nguy hiểm. Câu ở đây do đội viết riêng cho kiểm
thử, không chép từ kịch bản nào; tập giữ riêng S2 và S4 không được đọc khi viết mẫu.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Channel, Hazard, Vulnerable, WaterTrend
from cuunan.extraction.rules import analyse

MAC_KET, CAP_CUU, SAT_LO = Hazard.MAC_KET, Hazard.CAP_CUU_Y_TE, Hazard.SAT_LO


@pytest.mark.parametrize(
    ("text", "hazard"),
    [
        # nước ngang người, người yếu không lội ra được
        ("Nước ngang bụng rồi, ngoại 80 tuổi ngồi ôm cột nhà", MAC_KET),
        ("nuoc vo toi lung quan, me em gia yeu o mot minh", MAC_KET),
        ("Ông nội 78 tuổi leo không nổi lên gác, nước vô nhà rồi", MAC_KET),
        ("Hai cháu nhỏ đứng trên bàn, nước vô ngập nhà", MAC_KET),
        ("Nước tới cằm rồi", MAC_KET),
        # nước tới chỗ trú cao nhất
        ("Nước gần tới sàn gác, cả nhà ở trên đó", MAC_KET),
        ("nuoc me tran roi", MAC_KET),
        # ghe lật, bám trụ
        ("Chiếc ghe chở ba người vừa bị lật giữa dòng", MAC_KET),
        ("Xuồng của đội lật úp rồi", MAC_KET),
        ("ghe bi lat, 2 nguoi", MAC_KET),
        ("Chú tôi đang ôm trụ điện giữa dòng", MAC_KET),
        # sạt lở theo cách nói Quảng Nam, Huế
        ("Đất trụt xuống sau nhà, 4 người", SAT_LO),
        ("Trụt núi rồi, nhà 5 người", SAT_LO),
        ("Nước xói sập một vách nhà, 3 người", SAT_LO),
        # cấp cứu
        ("Ba em thở dốc, nằm không được", CAP_CUU),
        ("me toi ngop, khong nam duoc", CAP_CUU),
        ("Bà cụ lơ mơ, lay hoài không tỉnh", CAP_CUU),
        ("Cô ấy lỡ ca chạy thận hôm qua", CAP_CUU),
        ("Mẹ tôi hết insulin từ sáng", CAP_CUU),
        ("Nhà cúp điện mà ông đang phải chạy máy tạo oxy", CAP_CUU),
        ("Chồng em bị rắn lục cắn vào tay", CAP_CUU),
        ("chong em bi ran can", CAP_CUU),
        ("Ba em đau ngực dữ dội", CAP_CUU),
        ("Anh ấy bị điện giật nằm im", CAP_CUU),
        ("Vợ tôi bầu 8 tháng đang ra huyết", CAP_CUU),
        ("Bà nội tím tái cả người", CAP_CUU),
        ("Một em học sinh lọt hố ga trước cổng", CAP_CUU),
        ("Cháu sốt 40 độ", CAP_CUU),
    ],
)
def test_danger_phrase_is_caught(text, hazard):
    assert hazard in analyse(text).hazards


@pytest.mark.parametrize(
    ("text", "hazard"),
    [
        ("Nước ngập lưng chừng thềm, ông bà ở trên gác", MAC_KET),
        ("Đường ra chợ ngập ngang bụng, nhà ngoại trên đồi khô ráo", MAC_KET),
        ("Nước chưa tới gác đâu, ông bà khỏe", MAC_KET),
        ("Nước còn cách gác hơn một mét, nhà có ông bà", MAC_KET),
        ("Tôi trả tiền ghe rồi nha", MAC_KET),
        ("Lát ghe vô thì chở bà nội ra", MAC_KET),
        ("Xã dự trữ lương thực cho ba ngày", MAC_KET),
        ("Ba tôi bị ốm cấp trên cho nghỉ", MAC_KET),
        ("Rắn bò vô nhà, cần người bắt giùm", CAP_CUU),
        ("Không ai bị thương, không ai đau ngực hay khó thở", CAP_CUU),
        ("Anh có bị chảy máu không?", CAP_CUU),
        ("Bất động sản vùng lũ rớt giá", CAP_CUU),
        ("Mấy anh đang tìm tại xã Hòa Thịnh", CAP_CUU),
        ("Nước tràn qua bờ, coi chừng sập đê", CAP_CUU),
        ("Đất lở chắn đường lên xã", SAT_LO),
    ],
)
def test_look_alike_is_not_danger(text, hazard):
    assert hazard not in analyse(text).hazards


def test_heart_disease_is_not_the_verb_to_search():
    """Dạng gấp "tim" cũng là "tìm": người đang đi tìm không phải người bệnh tim."""
    for text in ("Đang tìm ghe vô xóm", "tim hai chau o dau", "Một đêm thót tim", "Bà tím tái"):
        assert Vulnerable.BENH_NEN not in analyse(text).vulnerable, text
    for text in ("Mẹ em bệnh tim", "ba toi bi tim mach", "Ông có bệnh tim và tiểu đường"):
        assert Vulnerable.BENH_NEN in analyse(text).vulnerable, text


def test_blind_people_and_the_dark():
    assert Vulnerable.KHUYET_TAT in analyse("Mẹ tui không thấy đường, ở một mình").vulnerable
    assert Vulnerable.KHUYET_TAT in analyse("Chú mù cả hai mắt").vulnerable
    assert Vulnerable.KHUYET_TAT not in analyse("Tối quá em không thấy đường về").vulnerable


@pytest.mark.parametrize(
    "text",
    [
        "Hai người lật ghe vớt được cả hai rồi",
        "Cụ đã được cáng vô trạm y tế xã rồi ạ",
        "Cả xóm đã xuống ghe đủ",
        "Em xin rút lại tin nhờ hồi sáng",
    ],
)
def test_rescue_already_done_is_read_as_safe(text):
    assert analyse(text).says_already_safe


# ---- "đã an toàn" đọc nhầm: tin còn gặp nạn mà bị xếp P3 (24/12/2026)


@pytest.mark.parametrize(
    "text",
    [
        # phủ định: "không ổn rồi", "chưa an toàn"
        "Nhà em không ổn rồi, nước lên nhanh lắm",
        "Nha em khong on roi nuoc vo nha roi",
        "Cả nhà chưa an toàn, nước lên nhanh",
        "Nhà em không còn an toàn nữa rồi",
        "Nhà em ai cũng không khỏe, bị sốt hết, nước ngập",
        "Nhà tôi không có ai khỏe để bơi, nước vô nhà rồi",
        # "làm ơn" cùng dạng gấp với "ổn"
        "Mọi người làm ơn cứu nhà tôi với, nước vô nhà rồi",
        "moi nguoi oi lam on giup nha em voi, nuoc vo nha roi",
        # chủ ngữ là nước, không phải người
        "Nước đã lên nhà lầu rồi, cứu với",
        "Nước đã vào trường, 20 học sinh còn trong lớp",
        "Nước lũ đã tới nhà hàng xóm, nhà em có cụ già",
        "nuoc dang da qua nha van hoa roi, 40 nguoi o trong do",
        # mới là câu hỏi, lời mong, việc cần làm
        "Mẹ em ở thôn 3 đã được cứu chưa ạ, nước vô nhà rồi",
        "Cả nhà cần chỗ an toàn, nước vô nhà rồi",
        "Đưa cả nhà tới chỗ an toàn giúp em với, nước vô nhà rồi",
        "Mong cả nhà được an toàn, giờ nước vô nhà rồi",
        "Nhà bác em có an toàn không ạ",
        # đồ đạc được đưa đi, không phải người
        "Đã đưa đồ đạc lên nhà trên rồi mà em còn ở dưới này",
        # "đừng dâng" không phải "đừng đăng"; "gõ giúp" không phải "gỡ giúp"
        "Trời ơi nước đừng dâng nữa, nhà em ngập tới giường rồi",
        "Cháu gõ giúp ông hàng xóm, nhà ông nước vô rồi",
    ],
)
def test_not_yet_safe_is_not_read_as_safe(text):
    assert not analyse(text).says_already_safe


@pytest.mark.parametrize(
    "text",
    [
        "Dạ nhà em ổn rồi, cảm ơn mọi người",
        "Mọi người đều an toàn rồi ạ",
        "Cả nhà em khỏe không cần giúp gì",
        "Không sao, cả nhà an toàn rồi",
        "Không cần cứu nữa, an toàn rồi ạ",
        "Cả nhà đang ở chỗ an toàn",
        "Nước ngập nên cả nhà đã qua nhà hàng xóm",
        "ca nha da len nha van hoa, ai cung khoe",
        "Mọi người đừng đăng nữa ạ, nhà em đã được cứu",
        "Nhờ mọi người gỡ bài giúp em",
    ],
)
def test_really_safe_is_still_read_as_safe(text):
    f = analyse(text)
    assert f.says_already_safe
    assert not f.partly_safe


@pytest.mark.parametrize(
    "text",
    [
        # vừa báo an toàn vừa kêu cứu, mất liên lạc, còn người chưa đi được: người trực gọi lại
        "Mẹ em đã được đưa đi, cứu ba em với",
        "Ba em đã ra ngoài kiếm ghe từ sáng, giờ không liên lạc được",
        "Mấy nhà kia đã được cứu rồi, nhà em thì chưa",
        "Xã đã sơ tán 20 hộ, còn 5 hộ chưa đi được",
        "Cả nhà đã lên nhà lầu, nước lên nhanh quá",
    ],
)
def test_safe_for_some_only_goes_to_a_human(text):
    f = analyse(text)
    assert f.partly_safe or not f.says_already_safe


# ---- cấp cứu nói theo cách thường ngày mà bộ quy tắc bỏ sót, tin rơi xuống P3 (24/12/2026)


@pytest.mark.parametrize(
    "text",
    [
        # thở
        "Ông nội em không thở được nữa",
        "ong noi em khong tho duoc",
        "Bà ngoại em thở hết nổi rồi",
        "Bà cụ thoi thóp rồi",
        "Bác bị suy hô hấp",
        # tim, não
        "Ba em bị đột quỵ sáng nay, chưa đưa đi viện được",
        "ba em dot quy roi",
        "Mẹ em bị nhồi máu cơ tim",
        "Ông nội ngưng tim rồi",
        "Mẹ em bị tụt huyết áp xỉu rồi",
        "Chị em xỉu rồi",
        "ba toi bi xiu",
        # không phản ứng
        "Ba em nằm im gọi không thưa",
        "Bà cụ không còn phản ứng gì",
        # chảy máu, chấn thương
        "Đầu ảnh chảy rất nhiều máu",
        "Bị tôn cắt chân, máu ra nhiều lắm",
        "Máu chảy không ngừng",
        "mau chay khong ngung",
        "Ông tôi té gãy cổ xương đùi",
        "Con em bị bỏng nước sôi",
        "con em bi phong nang",
        # sinh nở
        "Vợ em rặn đẻ rồi, chưa có ai tới",
        "Vợ em trở dạ rồi",
        "vo em tro da roi",
        "Vo em sap de roi",
        "Chị tôi bể ối rồi",
        "Vợ em vở ối rồi",
        "Vợ em vỡ nước ối",
        # máy thở, chạy thận, ngộ độc
        "Nhà có người cần thở oxy mà mất điện từ tối",
        "Mất điện mà ông em phải thở máy",
        "Mẹ tôi chạy thận mà ba ngày rồi chưa đi lọc máu được",
        "Em tôi uống nhầm thuốc sâu",
        "ba uong thuoc diet co",
        # đau dữ dội
        "Mẹ em đau bụng dữ dội từ tối",
        "Em bé bị lạnh tím hết người",
        # cần đi viện mà không đi được
        "Cần đưa mẹ đi viện gấp mà nước ngập",
        "ba em met lam, khong cho di vien duoc",
    ],
)
def test_everyday_words_for_a_medical_emergency(text):
    assert CAP_CUU in analyse(text).hazards


@pytest.mark.parametrize(
    "text",
    [
        # cùng dạng gấp với một từ cấp cứu, người gõ có dấu
        "Nhà em đã ngắt điện, kê đồ lên cao, nước mới tới sân",
        "Trời âm u quá, mưa hoài",
        "Chính quyền chưa có động thái gì",
        "Câu chuyện đã qua rồi",
        "Nước lên biết đi đâu để tránh",
        "Vợ ơi về nhà đi, nước tới sân rồi",
        "Chạy mau lên bà con ơi, nước tới ngõ rồi",
        "Ra mau, xe tới đón rồi",
        "Nước vô nhà, còn gỗ của ai trôi vô đây",
        "Em lò mò tìm đèn pin",
        "Chờ em xíu nha",
        "Đưa mẹ sang nhà hàng xóm rồi, nước tới sân",
        "dua me sang nha hang xom roi",
        "Mẹ sáng nay đi chợ chưa về",
        "Đê sắp vỡ, xã đang sập đê bao phía dưới",
        "Hết thuốc lá rồi, ai bán không",
        # chuyện cũ, phủ định
        "Chú bị đột quỵ 3 năm nay, nằm một chỗ",
        "Ông từng bị nhồi máu cơ tim năm 2020",
        "Không ai chảy máu, không ai xỉu",
        "Chưa ai bị đột quỵ hay nhồi máu gì đâu",
        "Nhà em không cần cấp cứu, chỉ xin gạo",
    ],
)
def test_same_folded_form_is_not_a_medical_emergency(text):
    assert CAP_CUU not in analyse(text).hazards


def test_story_and_wife_are_not_a_pregnancy():
    for text in ("Mọi chuyện đã ổn, cảm ơn bà con", "Vợ ơi về nhà đi"):
        assert Vulnerable.THAI_PHU not in analyse(text).vulnerable, text
    for text in ("Vợ em chuyển dạ rồi", "vo em chuyen da roi", "Vợ em vỡ ối", "Vo em sap de roi"):
        assert Vulnerable.THAI_PHU in analyse(text).vulnerable, text


# ---- nước sâu quá đầu, hết chỗ lánh, bám cây hay xà nhà mà tin rơi xuống P2, P3 (24/12/2026)


@pytest.mark.parametrize(
    "text",
    [
        "Nước ngập lút đầu rồi",
        "nuoc lut dau roi",
        "Nước đã qua khỏi đầu người, hai đứa nhỏ em bế trên vai",
        "Nước cao hơn đầu người rồi",
        "Nước gần lút mái, 4 người",
        "Nước lút nhà rồi, còn chừa cái nóc, cả nhà 5 người trên đó",
        "Nước sắp tới mái rồi",
        "Nước tới xà nhà rồi",
        "Nhà có 5 người đang đu trên xà nhà",
        "Em đang ở trên cây, nước chảy mạnh lắm",
        "Hai vợ chồng em ngồi trên ngọn cây từ tối qua",
        "ca nha dang leo tren cay",
        "Em leo lên cây cau đứng từ tối, sợ quá",
        "Em phải dỡ mái ngói chui lên rồi, có 4 người",
        "Tụi em phá trần chui lên nóc rồi",
        "Nước lên nữa là không còn chỗ nào leo lên",
        "Nước vô nhà cao lắm, hết chỗ tránh rồi",
        "Hai bà cháu ngâm trong nước cả đêm, lạnh cóng rồi",
    ],
)
def test_water_with_no_refuge_left_is_life_danger(text):
    f = analyse(text)
    assert {Hazard.NUOC_DANG, Hazard.MAC_KET} <= set(f.hazards), f.hazards


@pytest.mark.parametrize(
    "text",
    [
        "Có ai đang ở trên cây xăng Hòa Thịnh không, còn xăng không",
        "Xe hư ở trên cây cầu sắt",
        "Đang chạy tới trên cây số 7 thì xe chết máy",
        "Đồ đạc em kê lên nóc tủ lạnh hết rồi",
        "Nước tới sáng mai mới rút",
        "Lúa ngâm trong nước cả đêm hư hết",
        "Bánh xe lút bùn",
        "Nước mưa dột từ trên trần xuống",
        "Gió phá mái tôn nhà kho bay rồi",
        "Điểm sơ tán hết chỗ để xe rồi",
        "Nước chưa tới mái đâu",
        "Nước chưa lút đầu gối",
    ],
)
def test_high_places_and_water_words_that_are_not_people_in_danger(text):
    assert Hazard.MAC_KET not in analyse(text).hazards


# ---- người bị cuốn, mất tích, ghe chìm nói theo cách khác


@pytest.mark.parametrize(
    "text",
    [
        "Thằng Tí bị cuốn trôi rồi mọi người ơi",
        "Bé Na bị nước cuốn rồi",
        "Có đứa nhỏ bị trôi theo nước",
        "Chồng em bị trôi mất rồi",
        "chong em bi troi mat roi",
        "Ghe chìm rồi, bà con đang bơi",
        "Xuồng chìm giữa sông, 3 người đang bám can nhựa",
        "Lũ quét qua làng, nhiều nhà bị cuốn, nhiều người mất tích",
        "3 người mất tích sau lũ",
        "Xe khách bị lũ cuốn trôi, trên xe 20 người",
        "Không thấy con tôi đâu, nó qua cầu tràn từ chiều",
        "Tìm không ra ba em, nước cuốn mất cái chòi rồi",
        "Chồng em chèo ghe đi từ sáng chưa về, nước chảy xiết",
        "Ông Tư chèo xuồng đi đặt lưới từ hôm qua chưa về",
        "Ba mẹ con bị trôi theo dòng nước",
    ],
)
def test_swept_away_and_missing_people_in_other_words(text):
    f = analyse(text)
    assert {Hazard.NUOC_DANG, Hazard.MAC_KET} <= set(f.hazards), f.hazards


@pytest.mark.parametrize(
    "text",
    [
        "Con chó nhà em bị trôi theo nước",
        "Xe máy của em bị trôi mất rồi",
        "Đồ đạc trôi hết trơn",
        "Con gà bị cuốn trôi",
        "Ghe chìm rồi nhưng không có ai trên ghe",
        "Không thấy đường đi, trời tối",
        "Không thấy ai tới phát gạo",
        "Tìm không ra tiệm thuốc nào mở",
        "Chồng em đi làm chưa về",
        "Không ai mất tích",
        "Trâu bò bị trôi hết, người không sao",
        "Bò nhà em bị trôi mất rồi",
        "Cầu gỗ bị cuốn trôi rồi, không qua sông được",
        "Bè cá của em bị cuốn trôi",
        "Nhà em bị cuốn trôi hết đồ đạc",
        "Xuồng em bị chìm hồi sáng",
        "May không ai bị lũ cuốn",
    ],
)
def test_lost_things_and_waiting_are_not_missing_people(text):
    assert Hazard.MAC_KET not in analyse(text).hazards


# ---- sập nhà, núi lở có người bên trong mà tin không nói mấy người


@pytest.mark.parametrize(
    "text",
    [
        "Nhà tui sập rồi, còn kẹt má tui trong đó",
        "Cây đổ đè sập nhà, có người bên trong",
        "Sạt núi chôn 3 nhà",
        "Núi lở lấp nhà ông Ba, còn người trong đó",
        "Đất sạt vùi mất nhà bác Tư, chưa ai ra được",
        "Nhà sập, nghe có tiếng kêu bên trong",
        "sap nha roi, con nguoi o trong",
    ],
)
def test_collapse_with_someone_inside_is_life_danger_without_a_count(text):
    f = analyse(text)
    assert Hazard.SAT_LO in f.hazards
    assert Hazard.MAC_KET in f.hazards or f.people_count


@pytest.mark.parametrize(
    "text",
    [
        "Nhà kho sập rồi, không có ai bên trong",
        "Nhà có người già ở trong, tường nứt nhẹ",
        "Đất lở lấp đường vào nhà em",
        "Sạt đất lấp nhà kho",
        "Xã lắp nhà bạt cho bà con ở trong sân đồi",
        "Sập tường rào, may không có người ở trong",
        "Trong nhà có người già, tường bị nứt nhẹ",
    ],
)
def test_collapse_with_nobody_inside(text):
    assert Hazard.MAC_KET not in analyse(text).hazards


# ---- nước rút rồi lên lại: đọc thành "đang rút" thì mất luật tính mạng (24/12/2026)


@pytest.mark.parametrize(
    "text",
    [
        "Nước rút rồi giờ lại lên nhanh",
        "nuoc rut roi gio lai len nhanh",
        "Chiều nước rút giờ nước lên lại, cả nhà kẹt trên mái",
        "Hồi trưa nước xuống, tối nay nước lên tiếp",
        "Nước giảm được chút rồi dâng cao trở lại",
        "Nước đứng được một lúc giờ lên nữa",
    ],
)
def test_water_that_rises_again_is_rising(text):
    assert analyse(text).water_trend == WaterTrend.DANG_LEN


@pytest.mark.parametrize(
    "text",
    [
        "Nước đang rút dần rồi",
        "Nước rút bớt rồi, đừng đăng lại nữa",
        "Nước rút rồi, em lên nhà trên dọn dẹp",
        "Nước rút rồi, nếu tối nay lên lại thì em báo",
        "Nước rút rồi, sợ đêm nay nước lên lại",
        "Nước xuống rồi, đăng lên cho mọi người biết",
    ],
)
def test_water_that_is_going_down_is_still_going_down(text):
    assert analyse(text).water_trend == WaterTrend.DANG_RUT


@pytest.mark.parametrize(
    "text",
    [
        "Cả nhà 4 người kẹt trên mái, đang chờ nước rút",
        "Kẹt trên mái, không biết bao giờ nước rút",
        "Kẹt trên gác, chừng nào nước rút vậy",
        "Kẹt trên mái, đợi nước xuống mà chưa thấy",
        "Kẹt trên mái, chờ nước rút rồi mới xuống được",
        "ket tren mai cho nuoc rut ma khong rut",
        "Kẹt trên mái, nước rút chưa mọi người",
        "Kẹt trên mái, nước không rút",
    ],
)
def test_waiting_for_the_water_to_go_down_is_not_going_down(text):
    assert analyse(text).water_trend != WaterTrend.DANG_RUT


@pytest.mark.parametrize(
    "text",
    [
        "Chiều nước rút giờ nước lên lại, cả nhà kẹt trên mái, xã Hòa Thịnh",
        "Cả nhà 4 người kẹt trên mái, đang chờ nước rút, xã Hòa Thịnh",
    ],
)
def test_people_on_the_roof_while_the_water_is_not_falling_are_p1(center, text):
    assert center.ingest(text, Channel.SMS, phone="0900000351").priority == "P1"


# ---- trẻ sơ sinh nói theo cách khác


@pytest.mark.parametrize(
    "text",
    [
        "bé nhà em 4 tháng, nước ngập tới giường",
        "be nha em 4 thang",
        "Cháu nhỏ nhất 8 tháng",
        "Con gái em được 5 tháng",
        "Bé mới được 20 ngày",
        "Đứa út 3 tháng, đứa lớn 4 tuổi",
        "Nhà có em bé còn bú mẹ",
        "Con em mới đầy tháng",
    ],
)
def test_infants_in_other_words(text):
    assert Vulnerable.TRE_SO_SINH in analyse(text).vulnerable


@pytest.mark.parametrize(
    "text",
    [
        "Con em đi làm 3 tháng mới về",
        "Bé nhà em nghỉ học 3 ngày rồi",
        "Cháu bị cô lập 2 ngày rồi",
        "Con em bầu 8 tháng",
        "Vợ em bầu bé 7 tháng",
        "Con chó 3 tháng",
        "Cháu sốt 3 ngày",
        "Nhà em bị ngập 5 ngày nay, có hai cháu nhỏ",
    ],
)
def test_months_and_days_that_are_not_an_age(text):
    assert Vulnerable.TRE_SO_SINH not in analyse(text).vulnerable


# ---- còn trú trên gác, lầu, tra trong nhà ngập: bị kẹt mà còn chỗ trú là P2, không phải P3 (hướng dẫn gán nhãn)


@pytest.mark.parametrize(
    "text",
    [
        "Nước vào nhà rồi, cả nhà đang trên gác lửng",
        "nuoc vo nha roi, ca nha dang o tren gac",
        "Nhà 4 người ở trên lầu 2 ngày rồi, tầng trệt ngập",
        "Tụi em leo lên gác hết rồi, nước còn ngang cửa sổ",
        "Nước vô nhà, 5 người dọn hết lên tra",
        "Hai ông bà ở trên tầng 2, dưới nhà ngập một mét",
        "Mấy mẹ con đang trú trên sân thượng, nước ngập xung quanh",
        "ong ba len gac tu toi, nuoc ngap duoi nha",
    ],
)
def test_family_upstairs_in_a_flooded_house_is_p2(center, text):
    assert center.ingest(f"{text}, xã Hòa Thịnh", Channel.SMS, phone="0900000361").priority == "P2"


@pytest.mark.parametrize(
    "text",
    [
        "Đã kê đồ đạc lên gác hết, nước mới tới sân",
        "Tui ở lầu 3 khu tập thể, không ngập, hỏi giùm có phát gạo không",
        "Nhà có gác, nước chưa vô nhà",
        "Nước rút khỏi gác rồi, đang dọn bùn",
        "Đường lên Trà Tân ngập, xe đừng đi",
        "Cả nhà đã lên gác lửng, nước đứng rồi, mọi người đều khỏe, chỉ cần ghi nhận",
        "Có người đứng gác hai đầu cầu tràn, nước chảy xiết",
        "Ở trên này mưa hoài, đường ngập, nhà em không sao",
    ],
)
def test_upstairs_words_that_are_not_a_family_cut_off(center, text):
    assert center.ingest(f"{text}, xã Hòa Thịnh", Channel.SMS, phone="0900000362").priority == "P3"


# ---- chỗ đứng cuối cùng, thuyền trôi còn người, đất đá ập vào nhà còn người (dò thử lần hai 24/12)


@pytest.mark.parametrize(
    "text",
    [
        "3 người đang ngồi trên trần nhà, nước sát chân",
        "Cả nhà chui lên trần la phông, nước lên tới nơi",
        "ca nha leo len tran nha roi, nuoc con len",
        "Hai vợ chồng đứng trên tủ quần áo, nước còn lên",
        "Tụi em đứng trên bàn, nước còn lên nữa",
        "Đang đứng trên bàn thờ, nước còn lên",
        "mấy anh em đang đu trên cột điện, nước xiết",
        "mấy anh công nhân bám trụ điện, nước chảy xiết",
        "Nhà trệt không lầu, nước tới cửa sổ, mấy mẹ con đứng trên giường",
        "Nhà cháu không có tầng, nước ngang cửa sổ rồi, hai bà cháu",
        "Thuyền đứt dây trôi ra giữa sông, trên thuyền có 2 ông cháu",
        "Nhà bè đứt neo trôi ra sông có 3 người",
        "Đất sau nhà ập xuống bếp, vợ tôi còn ở trong",
        "Đất đá tràn vào nhà, con tôi còn trong phòng",
        "Núi đổ ập xuống nhà, bên trong còn 3 người",
        "3 người bị kẹt giữa dòng nước chảy xiết",
    ],
)
def test_last_place_to_stand_and_people_carried_or_buried_are_p1(center, text):
    assert center.ingest(f"{text}, xã Hòa Thịnh", Channel.SMS, phone="0900000363").priority == "P1"


@pytest.mark.parametrize(
    "text",
    [
        "Đã treo quạt lên trần nhà, nước tới sân",
        "Nước nhỏ giọt từ trần nhà xuống, nhà dột",
        "Đặt đồ lên bàn thờ cho khỏi ướt, nước tới hiên, nước còn lên",
        "Cột điện ngã ngoài đường, nước lên",
        "Có anh thợ leo cột điện sửa đường dây rồi, cảm ơn",
        "Đất đá tràn xuống đường, xe không qua được",
        "Bè lục bình trôi đầy sông, nước lên",
        "Nhà không có tầng nhưng nền cao, nước chưa vô",
        "Thuyền trôi mất rồi, không có ai trên thuyền",
        "Thuyền chở gạo trôi mất, nhà em cần hỗ trợ",
        "Hồi tối đứng trên bàn, giờ nước rút hết rồi",
        "Đội mình có 2 ca nô, nước chảy xiết quá chưa vô được, bà con ai cần thì gửi định vị",
    ],
)
def test_words_like_a_last_refuge_are_not_p1(center, text):
    assert center.ingest(f"{text}, xã Hòa Thịnh", Channel.SMS, phone="0900000364").priority != "P1"
