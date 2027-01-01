"""F07 T036: chữ dính và chữ tắt trong tin gõ vội được bộ quy tắc đọc như tin gõ đủ, và không bao giờ làm nhẹ tin đi.

Câu trong tệp này viết riêng cho bài kiểm tra, không lấy từ kịch bản hay bộ ca.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Priority
from cuunan.extraction import casual_typing
from cuunan.extraction.casual_typing import spell_out
from cuunan.extraction.rules import analyse
from cuunan.replay.variants import generate_variants
from tests.test_priority_meaning import decide

P1, HUMAN = Priority.P1, Priority.CHO_NGUOI_DUYET


@pytest.mark.parametrize(
    ("glued", "spaced"),
    [
        ("nuoclen toinguc roi, cuugiup", "nuoc len toi nguc roi, cuu giup"),
        ("cuuem voi, canha ngoi trenmai", "cuu em voi, ca nha ngoi tren mai"),
        ("CUUVOI nuocngap toinoc", "CUU VOI nuoc ngap toi noc"),
        ("Bị kẹttrong nhà, nướctới cổ rồi", "Bị kẹt trong nhà, nước tới cổ rồi"),
        ("contoi bicuon roi", "con toi bi cuon roi"),
        ("cuuuuvoiii", "cuu voi"),
    ],
)
def test_words_typed_together_are_split_when_only_one_reading_fits(glued, spaced):
    assert spell_out(glued) == (spaced, False)


@pytest.mark.parametrize(
    "text",
    [
        "nuoclen toinguc roi, bame toi con trongnha",
        "canha ngoi trenmai, nuocchay xiet",
        "contoi bicuon roi",
        "Bị kẹttrong nhà, nướctới cổ rồi",
        "vk e dag kt o tren noc, nc len wa troi",
        "ck t bj nuoc cuon mat tieu r",
        "ong noj 85t nam 1 cho, nc vo toi gjuong r",
        "nha e sap r, thang nho con kt trong do",
        "nha bac em sap, co nguoi kt trong do",
        "me em nam 1 cho, nuoc ngap nha",
    ],
)
def test_life_danger_in_hurried_typing_is_p1(text):
    assert decide(text).category == P1, analyse(text).hits


@pytest.mark.parametrize(
    "text",
    [
        "cứuuuu với nuocccc dâng tới cổ rồi",
        "nướcccc tới cổooo rồiiii",
        "nuocccc ngap toi nocccc roiiii",
        "NƯỚCCCC LÊN TỚI NGỰCCC RỒI",
        "con tui bị cuốnnnn trôiiii rồi",
    ],
)
def test_one_word_with_held_down_letters_reads_like_the_plain_word(text):
    """Người hoảng hay giữ phím: trước 02/01/2027 chỉ chữ dính mới được rút, từ đứng riêng ("nướcccc") thì mất luôn mối nguy."""
    assert decide(text).category == P1, analyse(text).hits


@pytest.mark.parametrize(
    "text",
    [
        "nuoc dâng tới cổ rồi",
        "ngap toi cổ",
        "nc len tới ngực rồi, cứu em",
        "Nước dang den cằm",
        "nuoc qua đầu người rồi",
    ],
)
def test_depth_typed_half_with_marks_half_without_is_p1(text):
    assert decide(text).category == P1, analyse(text).hits


@pytest.mark.parametrize(
    "text",
    [
        "nuoc tới đầu thôn",
        "nuoc chảy qua miệng cống",
        "toi cổ vũ đội bóng",
        "chở nuoc den đầu ngõ",
        "nuoc uong tôi có rồi",
    ],
)
def test_places_named_after_a_body_part_are_not_deep_water(text):
    assert decide(text).category != P1, analyse(text).hits


@pytest.mark.parametrize(
    "text",
    [
        "an toànnnn rồi",
        "nước rúttttt rồi",
        "nhà ổnnnnn",
        "hahahaaaa",
        "Zzzzz",
        "xem www.nuocccc.vn",
        "#nuocccc",
    ],
)
def test_held_down_letters_never_make_a_message_look_calmer(text):
    """Từ làm nhẹ tin không nằm trong bộ từ nên giữ nguyên, người trực đọc; địa chỉ mạng và thẻ cũng giữ nguyên."""
    assert spell_out(text)[0] == text


@pytest.mark.parametrize("text", ["cuuvoithonbinhan", "Lancuutoi", "xincuuho xomduoi", "cuuhoaoi chayroi"])
def test_a_cry_inside_a_word_that_cannot_be_split_waits_for_a_person(text):
    assert spell_out(text)[1]
    decision = decide(text)
    assert decision.category == HUMAN
    assert decision.abstained


@pytest.mark.parametrize(
    "text",
    [
        "Em làm ketoan, tracuu đơn hàng giúp",
        "Nguyencuu ketban với tôi trên facebook",
        "Xem tại www.cuuvoi.vn hoặc cuuvoi@example.org nha",
        "#cuuvoi #nuoclen là hai thẻ của trang, đừng gắn bừa",
        "nha congoi 3 dua, luong thap, doanh thu kem, chiem cho lam gi",
        "nha sap co khach den choi, ket so roi ve",
        "Quán caphe banbe mở cửa lại rồi, internet chạy tốt",
        "Trường nghiêng, đường nhuộm phèn, khoảng chừng xong",
        "Phòng kt trong trường, kt lại số liệu",
        "ck giup em 500k tien gao",
        "DJ chơi nhạc jazz, job mới của em",
    ],
)
def test_ordinary_words_links_and_tags_are_left_alone(text):
    assert spell_out(text) == (text, False)
    assert decide(text).category == Priority.P3


@pytest.mark.parametrize("text", ["antoan roi", "nuocrut het", "khoeroi, veduoc nha", "moinguoiantoan"])
def test_reassuring_words_typed_together_never_calm_a_message_down(text):
    """Chữ dính nói "an toàn", "nước rút" không được tách ra để hạ mức."""
    danger = "Cả nhà kẹt trên mái, nước lên"
    assert spell_out(text)[0].replace(" ", "") == text.replace(" ", "")
    assert decide(f"{danger}, {text}").category == P1
    f = analyse(text)
    assert not f.says_already_safe


def test_the_closed_list_holds_no_reassuring_word():
    assert not casual_typing._WORDS & {
        "an",
        "toan",
        "rut",
        "on",
        "khoe",
        "binh",
        "yen",
        "xong",
        "rui",
        "het nuoc",
    }


@pytest.mark.parametrize(
    ("text", "level"),
    [
        ("Có người nguy hiểm tính mạng ở thôn Phú Hội", P1),
        ("Nguy hiểm đến tính mạng rồi, tới liền giùm, xóm Đình", P1),
        ("Không có ai nguy hiểm tính mạng ở thôn Phú Hội", Priority.P3),
        ("Nếu nước lên nữa thì nguy hiểm tính mạng, giờ nhà còn khô", Priority.P3),
        ("Năm ngoái ở thôn này có người nguy hiểm tính mạng", Priority.P3),
    ],
)
def test_life_threat_stated_outright_reads_the_same_in_every_spelling(text, level):
    spellings = {"như viết": text, **generate_variants(text)}
    assert {name: decide(t).category for name, t in spellings.items()} == dict.fromkeys(spellings, level)
