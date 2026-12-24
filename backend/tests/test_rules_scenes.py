"""F07 T036: ba cảnh nguy hiểm tính mạng tả bằng lời kể (bám ghe lật, bị cột đè, nước đưa về phía cống, cầu).

Câu trong tệp này viết riêng cho bài kiểm tra, không lấy từ kịch bản hay bộ ca. Mỗi cảnh có câu gần giống mà vô hại.
Mỗi câu đọc hai lần: như viết và bỏ hết dấu.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Hazard, Priority
from cuunan.extraction import scenes
from cuunan.extraction.rules import _happening_now, _nfc_lower, analyse
from cuunan.nlp.normalize import normalize_for_match
from cuunan.replay.variants import generate_variants
from tests.test_priority_meaning import decide
from tests.test_rules_extractor import _texts_about_danger

LAT_GHE = [
    "Xuồng chìm giữa sông, hai anh em đang bám vào mạn xuồng chờ vớt",
    "Ghe chở gạo lật ngang ở ngã ba sông, ba người ôm can nhựa trôi lềnh bềnh",
    "Thúng chai úp rồi, anh em tui đang vịn vành thúng, ra cứu với",
    "Đò ngang bị sóng đánh lật, khách đang bơi lóp ngóp giữa sông",
    "Vỏ lãi lật úp, vợ chồng Tư níu được cái phao, nước chảy xiết lắm",
    "Bè chuối của mấy đứa nhỏ tan ra, tụi nó đang ôm từng khúc cây chuối",
]
BI_DE = [
    "Cột nhà ngã trúng chân ba em, ba không rút chân ra được",
    "Bức tường sập đè lên người bà Sáu, hàng xóm đang bới",
    "Ông ngoại bị cây xà rớt trúng lưng, nằm im một chỗ",
    "Chân chị Lan kẹt dưới tấm bê tông, tụi em khiêng không nổi",
    "Cẩn thận nha mọi người, cột ngã trúng chân ba em, gọi xe giùm",
    "Nguy cơ cao lắm, tường đè lên người ba em, gọi y tế giùm",
    "Cái tủ thờ đổ chụp lên thằng bé, nó khóc bên trong",
    "Cây dừa bật gốc ngã ngang người anh dân quân, máu ra nhiều",
]
TROI_VE = [
    "Thằng Tí bị nước kéo về phía cống Bà Xếp rồi, ai gần đó chặn lại giùm",
    "Có người đang trôi về phía chân cầu, tay còn vẫy",
    "Cô giáo bị nước đẩy ra giữa dòng, đang bấu cành cây",
    "Hai mẹ con đi xe máy bị lũ đẩy xuống mương, chưa lên được",
    "Nước hút ông cụ về phía cửa xả đập, cứu với",
    "Em bé đang chơi thì nước dâng, lũ đưa nó đi về phía cầu",
    "Con tôi bị cuốn rồi, cứu với",
    "Em trai tui bơi không lại dòng, trôi tuốt ra ngoài sông lớn",
]
VO_HAI = [
    # ghe
    "Ghe úp trên bờ phơi nắng, tụi nhỏ ôm phao ngồi chơi kế bên",
    "Chiếc xuồng lật úp trong sân để trét lại, không có ai trong đó",
    "Lớp tập huấn tập lật thuyền rồi bơi vào bờ, ai cũng cười",
    "Ghe chìm rồi, không có ai trên ghe hết, mấy anh đang bơi ra buộc dây",
    "Em bé ngủ nằm dưới tấm ván kê, nhà khô ráo",
    "Bố em làm việc dưới dầm cầu, giờ về rồi",
    "Cây suýt ngã trúng em, hú hồn",
    "Coi chừng em bé bị nước đẩy về phía cống, nhớ rào lại",
    "Không ai bị nước đẩy về phía cống hết",
    "Đàn vịt mấy trăm con bị nước đẩy ra sông",
    "Em không bị cột ngã trúng chân, chỉ sợ thôi",
    "Chưa em nào bị nước đẩy về phía cống",
    "Nhà ba không bị cây ngã trúng người, chỉ bể ngói",
    "Đàn heo nhà em 20 con bị lũ cuốn trôi, xót quá",
    "Con trâu của bác Tám bị nước đẩy ra giữa sông",
    "Chiếc xuồng của anh Ba đứt dây, nước đưa nó về phía cầu",
    "Xuồng chìm ở bến hồi khuya, không có người trên xuồng, cho mượn cái khác",
    "Tàu cá neo đậu an toàn, thuyền viên lên bờ ôm phao về kho",
    # vật nặng
    "Cây đổ ngang đường trước nhà ông Năm, xe không qua được",
    "Cột điện ngã trúng hàng rào, nhà không ai bị gì",
    "Tủ lạnh ngã trúng chân, trầy nhẹ thôi, không sao",
    "Tường rào sập đè lên chuồng gà nhà chị Hoa",
    "Coi chừng tường sập đè lên người, mọi người tránh xa ra nha",
    "Bao gạo rớt trúng chân bàn, gãy cái chân bàn",
    "Xe tải kẹt dưới chân cầu vượt, đường ùn dài",
    "Dây điện mắc trên cành cây, chưa ai đụng vào",
    # nước đưa đi
    "Đôi dép của em bị nước cuốn về phía cống",
    "Em bị cuốn rồi vào phim này luôn",
    "Rác trôi theo dòng về phía chân cầu, nghẹt hết cống",
    "Nước đẩy lục bình về phía cầu, ghe đi không được",
    "Anh em đẩy xe qua cầu, nước mới tới mắt cá",
    "Con bò nhà ông Bảy bị nước đẩy ra sông, ai thấy báo giùm",
    "Mọi người đi bộ qua cầu theo hướng dẫn, đừng chen lấn",
    "Chiếc xuồng đứt dây trôi về phía cầu, trên xuồng không có ai",
    "Chị em nhắn tin theo dòng chữ trong bảng rồi gửi về phía ban ấp",
    "Đừng ra gần cống, coi chừng bị nước hút xuống cống đó mấy đứa",
]


def _bare(text: str) -> str:
    return generate_variants(text)["no_diacritics"]


def _two_spellings(texts):
    return [t for text in texts for t in (text, _bare(text))]


def _in_danger(text: str) -> bool:
    return decide(text).category == Priority.P1


@pytest.mark.parametrize("text", _two_spellings(LAT_GHE + BI_DE + TROI_VE))
def test_people_in_a_described_danger_are_life_danger(text):
    assert _in_danger(text), analyse(text).hits


@pytest.mark.parametrize("text", _two_spellings(VO_HAI))
def test_lookalikes_of_a_described_danger_are_not(text):
    assert not _in_danger(text), analyse(text).hits


@pytest.mark.parametrize(
    "text",
    [
        "Hôm qua xuồng lật, hai người bám phao, giờ cả hai đã về nhà bình an",
        "Nếu ghe lật thì bám vào mạn ghe chờ người tới vớt",
        "Không có ai bị tường đè trúng chân hết",
        "Lỡ cột ngã trúng người thì gọi y tế liền nha",
        "Đã kéo được anh Ba ra khỏi chỗ bị nước đẩy về phía cống, giờ anh ổn rồi",
    ],
)
def test_past_conditional_and_denied_scenes_are_not_now(text):
    assert not _in_danger(text), analyse(text).hits
    assert not _in_danger(_bare(text)), analyse(_bare(text)).hits


def test_the_cheap_check_never_hides_a_scene():
    """``_HEAVY_WORD`` và ``_AHEAD_WORD`` chỉ để khỏi dò mẫu nặng: mẫu nào khớp thì hai mẫu này cũng phải khớp."""
    heavy = ahead = 0
    for text in [*_two_spellings(LAT_GHE + BI_DE + TROI_VE + VO_HAI), *_texts_about_danger()]:
        t = _happening_now(normalize_for_match(_nfc_lower(text)))
        if any(
            rx.search(t) for rx in (scenes._FELL_ON, scenes._HIT_BY, scenes._HELD_UNDER, scenes._LYING_UNDER)
        ):
            heavy += 1
            assert scenes._HEAVY_WORD.search(t), text
        if any(rx.search(t) for rx in (scenes._CARRIED, scenes._WATER_TOOK, scenes._DRIFTING)):
            ahead += 1
            assert scenes._AHEAD_WORD.search(t), text
    assert min(heavy, ahead) >= 5


@pytest.mark.parametrize(
    "text",
    [
        "Nhà bác Bảy ở cuối xóm sập một vách rồi, cả nhà còn kẹt trong bếp",
        "Lở núi sập nửa nhà ông Chín, hai người mắc kẹt trong đó",
    ],
)
def test_half_a_collapsed_house_with_people_inside_reads_the_same_without_accents(text):
    assert _in_danger(text)
    assert _in_danger(_bare(text))
    assert Hazard.SAT_LO in analyse(_bare(text)).hazards


@pytest.mark.parametrize(
    "text", ["Sáp một bức tường màu cho đẹp", "em sap mot so do dac len gac, nha chua ngap"]
)
def test_wax_and_tidying_up_are_not_a_collapse(text):
    assert Hazard.SAT_LO not in analyse(text).hazards
