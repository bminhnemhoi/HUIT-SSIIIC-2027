"""Tin nói thẳng "có người nguy hiểm tính mạng" (F06, F11, 24/12/2026).

Trước đây bộ quy tắc không có chữ "tính mạng": tin chỉ nói vậy thì thành P3, không luật nào kích hoạt. Tin là tin tổng hợp.
"""

import pytest

from cuunan.extraction.rules import analyse
from cuunan.nlp.normalize import normalize_for_match
from tests.test_priority_meaning import HUMAN, P1, P3, decide

CODE = "R_TINH_MANG_NOI_THANG"

STATED = [
    "Có người nguy hiểm tính mạng ở thôn Phú Lợi, xã Hòa Thịnh",
    "nguy hiểm đến tính mạng rồi, thôn Phú Lợi xã Hòa Thịnh",
    "Ba em đang nguy hiểm tới tính mạng, thôn Phú Lợi",
    "tính mạng bị đe dọa, thôn Phú Lợi xã Hòa Thịnh",
    "Tính mạng cả nhà em đang bị đe dọa",
    "Tính mạng mẹ tôi đang nguy kịch",
    "tính mạng nguy cấp, xã Hòa Thịnh",
    "Ông nội em nguy kịch rồi, thôn Mỹ Xuân",
    "Có hai người đang nguy kịch ở xóm Bàu",
    "nguy cấp lắm rồi, cứu gấp thôn Phú Lợi xã Hòa Thịnh",
    "sắp chết rồi cứu em với, thôn Phú Lợi",
    "Bà em sắp chết rồi, thôn Phú Lợi",
    "Tụi em sắp chết hết rồi, xã Hòa Thịnh",
    "Không sống nổi nữa rồi, cứu với, xã Hòa Thịnh",
    "Chắc nhà em chết hết mất, xã Hòa Thịnh",
    "Ba em không qua khỏi mất, xin giúp",
    "Có người sắp mất mạng ở thôn Phú Lợi",
    "Cả nhà đang cận kề cái chết",
    "Mạng sống mẹ con em đang bị đe dọa",
    "Chậm chút nữa là chết người, xã Hòa Thịnh",
    "Không ai tới là chết hết, thôn Phú Lợi",
    "Someone's life is in danger in Hoa Thinh",
    "We are going to die here, Hoa Thinh",
]


@pytest.mark.parametrize("text", STATED)
@pytest.mark.parametrize("fold", [False, True], ids=["co_dau", "khong_dau"])
def test_a_direct_statement_that_a_life_is_in_danger_is_p1_with_a_reason(text, fold):
    d = decide(normalize_for_match(text) if fold else text)
    assert d.category == P1, (d.rule_hits, d.rationale_vi)
    assert any(h.startswith("R_TINH_MANG_") for h in d.rule_hits)


def test_the_rule_code_and_the_sentence_say_what_was_read():
    d = decide("Có người nguy hiểm tính mạng ở thôn Phú Lợi, xã Hòa Thịnh")
    assert CODE in d.rule_hits
    assert "tin nói thẳng có người nguy hiểm tính mạng" in d.rationale_vi


NOT_NOW = [
    # phủ định
    "Mẹ em bị trầy chân, không nguy hiểm tính mạng",
    "Ông em chưa nguy hiểm tới tính mạng",
    "Không ai nguy kịch, nhà em ổn",
    "Hết nguy kịch rồi, bác sĩ nói ổn",
    # giả định, tương lai
    "Nếu nước lên nữa thì nguy hiểm tính mạng",
    "Có thể nguy hiểm tính mạng nếu nước lên thêm",
    # đã qua
    "Lúc nãy nguy hiểm tính mạng, giờ đã an toàn",
    "Hôm qua ba em nguy kịch, giờ khỏe rồi",
    "Năm ngoái ông em suýt chết vì lũ",
    # cảnh báo chung, tin tức
    "Lũ lớn nguy hiểm tính mạng người dân, bà con chú ý",
    "Cảnh báo: đi qua ngầm tràn rất nguy hiểm tính mạng, bà con đừng đi",
    "Bảo vệ tính mạng và tài sản của người dân là trên hết",
    # nói quá, đồ vật, vật nuôi, hoa màu
    "Đói sắp chết, ai có mì không",
    "Mệt gần chết mà chưa dọn xong bùn",
    "Xe chết máy giữa đường",
    "Nước ngập sắp chết ruộng lúa rồi",
    "Con heo sắp chết rồi, ai mua không",
    "Con gà nhà em sắp chết",
    "Cấm leo lên cột điện, nguy hiểm chết người",
    "Gà vịt chết hết",
    "Nhà ở Thủy Thanh, xe máy ngập nước chết hết",
    "Thương anh chết mất",
    "Ruộng lúa sắp chết hết, xã có hỗ trợ không",
    "Chết cha, quên mang áo mưa",
    "Trận lũ 1999 chết nhiều người lắm",
    "Bác sĩ nói không nguy hiểm đến tính mạng, băng lại là được",
    "Mấy chậu cây sắp chết hết rồi",
    "Điện thoại sắp chết pin",
    "Nóng muốn chết, cúp điện hoài",
]


@pytest.mark.parametrize("text", NOT_NOW)
@pytest.mark.parametrize("fold", [False, True], ids=["co_dau", "khong_dau"])
def test_not_a_life_in_danger_now_does_not_fire(text, fold):
    d = decide(normalize_for_match(text) if fold else text)
    assert d.category != P1, (d.rule_hits, d.rationale_vi)
    assert CODE not in d.rule_hits


UNCLEAR = [
    "Có thể nguy hiểm tính mạng, thôn Phú Lợi",
    "Nghe nói có người nguy hiểm tính mạng ở thôn Phú Lợi",
    "Hình như có người sắp chết ở xóm Bàu",
    "Không biết có nguy hiểm tính mạng không, thôn Phú Lợi",
    "Hôm qua ba em nguy hiểm tính mạng, giờ em chưa biết sao",
    "Có người chết rồi ở thôn Phú Lợi",
    "Thông báo: tính mạng bị đe dọa, thôn Phú Lợi",
    "Ba em đau sắp chết",
    "Lạnh gần chết, xin cái mền",
    # có chữ về sự sống, cái chết mà không khớp cách nói nào đã biết
    "Mạng sống mẹ con em tính bằng giờ",
    "Tính mạng cả nhà phụ thuộc vào các anh",
    "Ở đây có thể chết người bất cứ lúc nào",
    "Con em sắp không xong rồi",
    "Bà ngoại em nguy lắm rồi, không biết sống được tới sáng không",
    "Sắp chết đói rồi, 4 ngày không có gì ăn, nhà ngập",
    "Nước lên chút nữa là nguy hiểm tính mạng",
]


@pytest.mark.parametrize("text", UNCLEAR)
@pytest.mark.parametrize("fold", [False, True], ids=["co_dau", "khong_dau"])
def test_when_it_is_unclear_a_person_reads_it_never_p3(text, fold):
    d = decide(normalize_for_match(text) if fold else text)
    assert d.category == HUMAN, (d.rule_hits, d.rationale_vi)
    assert "R_NGUY_HIEM_CHUA_RO" in d.rule_hits
    assert "nguy hiểm tính mạng" in d.rationale_vi


@pytest.mark.parametrize(
    "text",
    [
        "Lúc nãy mẹ em nguy kịch, giờ đã an toàn. Nhưng ba em nguy hiểm tính mạng rồi",
        "Mẹ em không nguy hiểm tính mạng nhưng ba em đang nguy kịch",
        "Bà con chú ý lũ lớn. Nhà em có người nguy hiểm tính mạng",
        "Hôm qua còn đỡ, giờ ba em nguy kịch rồi",
    ],
)
def test_one_person_out_of_danger_does_not_hide_another(text):
    assert decide(text).category == P1


@pytest.mark.parametrize("text", ["Gà vịt nhà tôi chết đuối hết rồi", "con heo nha toi chet duoi het roi"])
def test_drowned_animals_do_not_take_the_operators_time(text):
    assert decide(text).category == P3


def test_people_named_after_lost_animals_are_still_read():
    assert decide("heo ga troi het nha em co nguoi chet roi").category in (P1, HUMAN)


def test_a_conditional_with_lo_is_not_now():
    """Gõ không dấu thì "lo dap" còn là "lở đập" (sạt lở) nên chỉ kiểm bản có dấu."""
    assert decide("Lỡ đập vỡ thì tính mạng bị đe dọa").category != P1


def test_hearsay_with_an_emergency_word_keeps_its_old_p1():
    """ "Nguy kịch" đã là từ cấp cứu từ trước: chưa chắc cũng không hạ xuống."""
    assert decide("Nghe nói có người nguy kịch ở thôn Phú Lợi").category == P1


@pytest.mark.parametrize(
    "text",
    [
        # điều kiện "không được cứu" là đang nguy hiểm, không phải giả định
        "Nếu không cứu kịp thì ba em chết mất",
        "không ai tới cứu nguy hiểm tính mạng rồi, thôn Phú Lợi",
        "Thông báo khẩn: có người nguy hiểm tính mạng ở thôn Phú Lợi",
        "Thông báo: không ai tới là chết hết, thôn Phú Lợi",
        "Bà con chú ý, chậm chút nữa là chết người, xã Hòa Thịnh",
        "Thông báo: We are going to die here, Hoa Thinh",
        "Cứu em với không em chết mất",
        "Chúng tôi sẽ chết nếu không ai tới",
        "Mẹ em không qua khỏi nếu không có thuốc",
        "Chắc em không qua nổi đêm nay",
        "Không cứu là mất mạng đó",
        "Mẹ em không nguy hiểm tính mạng, nhưng ba em thì nguy kịch",
        "Ngoài vườn có người sắp chết, cứu với",
        "Nhịn đói 3 ngày rồi, bà em sắp chết",
        "Quá nguy kịch, ba em không tỉnh",
        "Đồ đạc trôi hết nguy hiểm tính mạng rồi, thôn Phú Lợi",
        "heo ga troi het nha em sap chet roi",
        "Bà em chưa qua cơn nguy kịch",
        "Mẹ em chưa thoát khỏi nguy hiểm tính mạng",
        "Có người bị nguy hiểm tính mạng không ai cứu",
    ],
)
def test_words_that_look_like_an_exception_but_are_not(text):
    assert decide(text).category == P1


def test_a_safe_clause_never_closes_a_stated_threat():
    d = decide("Má em đã vào viện rồi, má ổn. Ba em nguy hiểm tính mạng")
    assert d.category == P1
    assert "R_BAO_DA_AN_TOAN" in d.rule_hits


def test_plain_talk_is_untouched():
    assert decide("Cho hỏi giờ phát quà ở ủy ban").category == P3
    assert not analyse("Xe chết máy giữa đường").life_threat_stated


def test_the_unclear_code_is_not_a_ground_for_p1():
    """Tiền tố ``R_TINH_MANG`` là căn cứ của P1 ở máy trạng thái, chấm lại và POL-005: mã "chưa rõ" không được mang nó."""
    d = decide("Nghe nói có người nguy hiểm tính mạng ở thôn Phú Lợi")
    assert d.rule_hits
    assert not any(h.startswith("R_TINH_MANG") for h in d.rule_hits)


def test_the_life_score_agrees_with_the_reason():
    d = decide("Có người nguy hiểm tính mạng ở thôn Phú Lợi, xã Hòa Thịnh")
    assert d.criteria["L"] == 1.0
