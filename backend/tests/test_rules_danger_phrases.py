"""Cách nói báo nguy hiểm tính mạng mà bộ quy tắc từng bỏ sót (đo trên S3, tập được phép dùng để chỉnh).

Mỗi nhóm có câu phải bắt và câu bẫy cùng dạng gấp hoặc cùng từ nhưng không nguy hiểm. Câu ở đây do đội viết riêng cho kiểm
thử, không chép từ kịch bản nào; tập giữ riêng S2 và S4 không được đọc khi viết mẫu.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Hazard, Vulnerable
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
