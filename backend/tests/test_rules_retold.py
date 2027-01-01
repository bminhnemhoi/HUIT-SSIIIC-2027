"""Cách dân gọi người và cách dân kể: động từ trước, chữ đệm, nói tắt. Mỗi câu cấp cứu ở đây từng rơi P3 không kèm dấu hiệu nào."""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Hazard
from cuunan.extraction import retold
from cuunan.extraction.people import common_people
from cuunan.extraction.retold import retell
from cuunan.extraction.rules import analyse

DEADLY = {Hazard.MAC_KET, Hazard.CAP_CUU_Y_TE}


def _deadly(text: str) -> bool:
    return bool(DEADLY & set(analyse(text).hazards))


@pytest.mark.parametrize(
    "text",
    [
        # nước cuốn
        "Nước cuốn trôi mất mẹ em rồi",
        "nuoc cuon troi mat me em roi",
        "Nước cuốn luôn mẹ em rồi",
        "Nước cuốn phăng hai đứa nhỏ rồi",
        "Nước chảy mạnh cuốn ba em rồi",
        "Nước lôi ông nội em đi rồi",
        "Nước cuốn đứa em út rồi",
        "Nước cuốn bé Na rồi",
        "Lũ cuốn mất đứa con gái 5 tuổi của tôi",
        "Nước cuốn học sinh rồi",
        "Cuốn mất bà ngoại rồi",
        "Trôi mất mẹ em rồi",
        "troi mat me em roi",
        "Ghe chở hai vợ chồng trôi mất rồi",
        # rơi xuống nước
        "Ba em té sông",
        "me em te song",
        "Con em sẩy chân xuống mương",
        "Thằng nhỏ lặn không thấy lên",
        # sập, lở
        "Lớp học sập, còn học sinh bên trong",
        "Phòng học bị sập, mấy em còn kẹt bên trong",
        "Sập trường, mấy em học sinh còn ở trong",
        "Trạm y tế sập, bác Năm kẹt bên trong",
        "Nhà sập đè mẹ em",
        "nha sap de me em roi",
        "Sạt lở vùi dì Bảy",
        "Đất tràn vô nhà đè ba em",
        "Mất tích hai người",
        # y tế, tai nạn
        "Điện giật ba em rồi",
        "dien giat ba em roi",
        "Nước sôi đổ trúng thằng bé",
        "Mẹ em nằm im không nhúc nhích",
        "Mẹ em tím hết môi",
        "Anh hàng xóm tự tử",
        "Có người bị đột quỵ",
        "Bà cụ thở máy ở nhà mà điện cúp từ sáng",
        "Ba em thở máy mà nhà không có điện",
        # người ổn và người nguy chung một vế
        "Nhà không ai sao chỉ có bà nội bất tỉnh",
        "Ông ngoại đỡ rồi mà bà nội bất tỉnh",
        "Đứa nhỏ bất tỉnh mà nhà không có ai",
    ],
)
def test_told_another_way_is_still_an_emergency(text: str):
    assert _deadly(text)


@pytest.mark.parametrize(
    "text",
    [
        "Nghe chó sủa em chạy ra thì thấy bà nội bất tỉnh ngoài vườn",
        "Con chó sủa hoài em vô thì đứa nhỏ bất tỉnh",
        "Xe tải cán cô Lan",
        "Mẹ em không cử động được",
    ],
)
def test_what_the_rules_cannot_place_goes_to_a_person(text: str):
    found = analyse(text)
    assert _deadly(text) or found.life_threat_unclear


@pytest.mark.parametrize(
    "text",
    [
        "Nước cuốn trôi mất nhà em rồi",
        "Nước cuốn mất con bò nhà em rồi",
        "Nước cuốn luôn cái xe của ba em rồi",
        "Nước cuốn trôi mất hai con heo nhà dì Bảy",
        "Con bò nhà tôi bị nước cuốn mất rồi",
        "Con chó nhà bà Ba hôm qua bị rắn cắn, nay ăn lại được rồi",
        "Nước kéo rác về đầy sân nhà em",
        "Xe em rớt sông, người không sao",
        "Dép con em trôi mất rồi",
        "Con vịt lặn không thấy lên",
        "Coi chừng tường sập đè lên người, mọi người tránh xa ra nha",
        "Đừng ra gần cống, coi chừng bị nước hút xuống cống đó mấy đứa",
        "Sợ điện giật mẹ em nên nhà cúp cầu dao rồi",
        "Hồi nhỏ em té sông mà giờ bơi giỏi lắm",
        "Năm ngoái điện giật ba em, giờ khỏe rồi",
        "Mấy anh đang tìm tại xã Hòa Thịnh",
        "Tìm không thấy người phụ dọn bùn",
        "Quán sập tiệm rồi",
        "Lớp học sập hồi năm ngoái đã xây lại",
        "Chôn ông em rồi, cảm ơn bà con",
        "Phim có cảnh xe tông người",
        "troi mat em di dao",
        "xe can nguoi lai",
        "Xe em không nhúc nhích được",
        "Cô giáo cho nghỉ học vì nước ngập sân trường",
        "Nhà cúp điện từ sáng, máy giặt không chạy",
        "Nhà không ai sao chỉ có đồ đạc ướt hết",
    ],
)
def test_ordinary_sentences_with_the_same_words_stay_ordinary(text: str):
    found = analyse(text)
    assert not _deadly(text)
    assert not found.life_threat_unclear


def test_the_two_steps_show_their_work():
    """Người đọc mã thấy ngay câu nào thành câu nào."""
    assert common_people("nước cuốn mất đứa em út rồi") == "nước cuốn cháu bé rồi"
    assert retell("điện giật mẹ em rồi") == "mẹ em bị điện giật rồi"
    assert retell("dien giat me em roi") == "me em bi dien giat roi"
    assert retell("nước lên tới sân, nhà em còn khô") == "nước lên tới sân, nhà em còn khô"


def test_inside_the_house_is_not_inside_the_commune():
    """Dạng gấp bỏ dấu phẩy, nên "ở trong, xã Hòa Thịnh" và "ở trong xã" trông như nhau."""
    assert Hazard.MAC_KET in analyse("Nhà sập, 4 người ở trong, xã Hòa Thịnh").hazards
    assert Hazard.MAC_KET not in analyse("Nhà kho sập, 4 người ở trong xã qua dọn giúp").hazards


# Mỗi luật viết lại một câu, và câu đó chỉ được nhận nhờ đúng luật ấy. Câu gõ không dấu nằm ở cột hai; None: bỏ dấu thì câu đã
# được nhận bằng đường khác, hay mơ hồ tới mức không đọc ("tu tu" là "từ từ").
ONE_RULE_EACH = [
    ("Lũ cuốn phăng hai cháu nhỏ", "Lu cuon phang hai chau nho"),
    ("Nước nhấn chìm mẹ em rồi", "Nuoc nhan chim me em roi"),
    ("Cuốn luôn hai đứa nhỏ rồi", "Cuon luon hai dua nho roi"),
    ("Trôi luôn thằng bé rồi", "Troi mat ba em"),
    ("Hai đứa nhỏ trôi mất", "Hai dua nho troi mat"),
    ("Mẹ em bị nước dìm", "Me em bi nuoc dim"),
    ("Xuồng chở mẹ em bị cuốn", "Xuong cho me em bi cuon"),
    ("Ba em ngồi trong xe bị cuốn", "Ba em ngoi trong xe bi cuon"),
    ("Con em rớt mương rồi", "Con em rot muong roi"),
    ("Con em sẩy chân xuống mương", "Con em say chan xuong muong"),
    ("Con em nhảy xuống sông không thấy lên", "Con em nhay xuong song khong thay len"),
    (None, "Con em duoi nuoc"),
    (None, "Nha tre sap, con may chau trong do"),
    ("Sập lớp học, còn học sinh bên trong", "Sap lop hoc, con hoc sinh ben trong"),
    ("Đất đá đè ba em rồi", "Dat da de ba em roi"),
    ("Đất ập vào lấp hai đứa nhỏ", "Dat ap vao lap hai dua nho"),
    ("Tường đè ba em", "Nha sap de me em"),
    ("Ba em bị nhà đổ đè", "Ba em bi nha do de"),
    ("Hai người bị sạt lở đất đè", "Ba em bi sat lo chon"),
    ("Vùi cả nhà em rồi", "Vui lap hai nguoi roi"),
    ("Núi sập vô nhà, hai người đang kẹt", "Nui sap vo nha, hai nguoi dang ket"),
    ("Mất tích bé Na rồi", None),
    ("Chưa tìm ra mẹ em", "Chua tim ra me em"),
    ("Chưa thấy ba người về", "Chua thay ba nguoi ve"),
    ("Tìm chưa thấy cháu bé", "Tim chua thay chau be"),
    ("Điện giật trúng con em", "Dien giat trung con em"),
    (None, "Ran mo con em"),
    ("Xe máy đụng trúng con em", "Xe may dung trung con em"),
    ("Dầu sôi văng trúng mẹ em", "Dau soi vang trung me em"),
    ("Cháy bỏng mẹ em", "Chay bong me em"),
    ("Ba em nằm im ru không động đậy", "Ba em nam im ru khong dong day"),
    ("Ba em tím hết người rồi", "Ba em tim het nguoi roi"),
    ("Ba em vừa tự tử", None),
    ("Bà thở oxy điện tắt rồi", "Ba tho oxy dien tat roi"),
    (None, "Chi em de rot"),
]


@pytest.mark.parametrize("text", [t for pair in ONE_RULE_EACH for t in pair if t])
def test_each_rewriting_rule_earns_its_place(text: str):
    found = analyse(text)
    assert _deadly(text) or found.life_threat_unclear


@pytest.mark.parametrize("name", ["_ACCENTED", "_PLAIN"])
def test_no_rewriting_rule_is_idle(name: str, monkeypatch: pytest.MonkeyPatch):
    """Bỏ từng luật: phải có ít nhất một câu ở trên đổi kết quả. Luật không câu nào cần thì xóa, đừng để đó."""
    column = 0 if name == "_ACCENTED" else 1
    texts = [pair[column] for pair in ONE_RULE_EACH if pair[column]]
    table = getattr(retold, name)

    def read() -> list[tuple[bool, bool]]:
        return [(_deadly(t), analyse(t).life_threat_unclear) for t in texts]

    full, idle = read(), []
    for i, rule in enumerate(table):
        monkeypatch.setattr(retold, name, table[:i] + table[i + 1 :])
        if read() == full:
            idle.append(rule.into)
    # có dấu thì từ vựng của bộ luật đã đủ cho bốn luật đầu; "tìm tại" chỉ để khỏi nhận nhầm
    spare = {r"\1 bị đuối nước", "nhà bị sập", r"\1 bị rắn cắn", r"\1 chuyển dạ", "kiếm "}
    assert set(idle) <= (spare if name == "_ACCENTED" else set())
