"""Cảnh nguy hiểm kể theo cách luật chưa biết: người trực phải đọc, không để rơi xuống P2, P3.

Các tin viết sau khi đã có ba cảnh ở ``extraction/scenes.py``, chưa nhìn luật. Tin nguy hiểm được P1 hoặc chờ người
duyệt; tin gần giống mà vô hại thì không làm đầy hàng chờ. Nhãn do AI đặt, chưa rà.
"""

import pytest

from cuunan.domain.enums import Priority
from cuunan.extraction.rules import analyse
from cuunan.replay.variants import generate_variants
from tests.test_priority_meaning import decide

SEEN_BY_A_PERSON = {Priority.P1, Priority.CHO_NGUOI_DUYET}
DANGER = [
    "Xuồng cứu trợ va gốc cây lật, còn anh Phúc bám dây neo chưa kéo vào được",
    "ghe be cua ong Sau Rang vo doi, ong dang loi tim dua chau",
    "Phà nhỏ nghiêng rồi lật, hành khách la hét dưới nước",
    "Tháp nước đổ trúng nhà trọ, có cô sinh viên bị kẹt chân",
    "Mai hien sap, chi Lan bi de ngang lung khong nhuc nhich",
    "Đống gạch đổ, còn nghe con nít khóc bên trong",
    "Ba tôi đi vớt củi bị dòng nước cuốn ra giữa sông",
    "co nguoi mac o tru cau, nuoc xiet qua khong ai ra duoc",
    "Thằng cháu tôi sẩy chân, nước đẩy tuột về phía đập",
    "chi ay om khuc chuoi troi qua cho Vinh Tuong, ai co ghe ra gium",
    "Đất chuồi vô bếp, vợ tôi đang nấu cơm trong đó",
    "Cả gia đình ngồi trên bè chuối, dây néo đứt, bè trôi ra sông lớn",
    "Ghe chở cát bị sóng đánh úp, hai cha con bám vô thùng phuy trôi lềnh bềnh",
    "lat xuong roi moi nguoi oi, dang bam vao canh cay giua dong",
    "Đò chìm sát bến, còn một cụ chưa lên được bờ",
    "Thấy mấy người đứng trên nóc cái ca nô úp ngửa vẫy khăn",
    "Tấm đan bê tông rớt đè ngang đùi anh Lợi, rút không ra",
    "co bac kia bi cot nha de len nguoi, tho yeu lam",
    "Cây sao đổ, dưới tán cây còn người, nghe tiếng la",
    "Bà nội kẹt dưới đống ngói, tụi con bới bằng tay",
    "em toi truot chan nuoc keo ra mieng ho ga roi",
    "Có đứa nhỏ đang trôi về hướng cầu Bà Bộ, ai ở đó vớt giùm",
    "Chú bảo vệ bị nước đẩy lọt xuống cống hộp",
    "nuoc cuon chi hai ra gan dap roi, chi con noi dau",
    "Vỏ lãi đụng trụ cầu lật ngang, thằng Tí với ba nó chưa thấy nổi lên",
    "chiec do cho 5 nguoi vua chim o khuc cua, co 2 nguoi vo duoc bo",
    "Xuồng úp rồi mà thím Bảy còn đu bên hông, tay run lắm rồi",
    "be chuoi ra tan, may dua nho roi xuong nuoc",
    "Vách đất đổ ập xuống giường ngoại đang nằm",
    "nhà sàn sụp, có tiếng kêu ở dưới sàn",
    "cay dien rot trung nguoi di duong, nam im",
    "Đất đá tràn xuống lấp nửa người anh công nhân",
    "Cánh cửa sắt đổ ép ông nội vô vách, ông thở không được",
    "nuoc cuon mat thang Ti roi, nay gio kiem khong ra",
    "Mẹ em bị lũ xô té, giờ đang ôm cột điện giữa dòng",
    "Hai mẹ con đi xe máy qua cầu tràn, nước cuốn cả xe lẫn người",
    "Thằng nhỏ té xuống mương, nước cuốn đâu mất",
    "co ong kia truot chan xuong song",
    "Tàu cá gãy đôi ngoài phao số 0, thủy thủ còn ôm mảnh ván",
    "xuong lat o nga ba song, thay cai non voi ban tay",
    "Ca nô chở đoàn cứu trợ bị cây trôi tông lật nhào, hai anh rớt mất rồi",
    "Dầm cầu rớt xuống ngay chỗ mấy anh công nhân",
    "cong nhan bi gian giao sap vui duoi do",
    "Cây xà cừ bật gốc nằm đè lên cabin, tài xế còn trong đó",
    "Dì Năm lội qua đường bị nước hút vô miệng cống mất tiêu",
    "thay ao do troi ma hinh nhu co nguoi, gan cong ba Xeng",
    "Ông lão bán vé số bị nước quật ngã, trôi một đoạn rồi mắc vô hàng rào",
    "be Bi tuot tay me, nuoc keo di roi",
    "Ghe hàng đụng xà lan chìm mũi, chủ ghe nhảy ra rồi mà vợ còn trong khoang",
    "thuyen thung cua cau Hoa bi song dap lat, cau ay loi vao chua toi",
    "Mủng úp giữa đầm, hai ông cháu níu nhau kêu quá trời",
    "xuong may dut chan vit xoay vong giua lu, 6 nguoi tren do so lam",
    "Bức tường rào trường học đổ ra đường, có xe đạp của học trò bị vùi",
    "Tru anten nga xuong mai, ba Hai nam trong nha chua ra duoc",
    "Cây dương ngã ngang xe ba gác, ông chạy xe còn ở dưới",
    "Anh thợ điện bị trụ kẹp cứng một chân, mặt tái mét",
    "Có bạn nữ chụp hình trên cầu trượt té, nước cuốn xuống dưới xa lắm",
    "Chau Ty roi xuong muong, chay ra huong cong lon",
    "Cô giáo dắt học trò qua ngầm, một em bị tuột tay trôi đi",
    "Ong noi bi nuoc xo dap vao tru cau, dang om tru",
    "Ghe chết máy giữa sông, trên ghe có 4 người, nước đẩy đi nhanh quá",
    "Chú bị nước cuốn mất tiêu rồi",
    "Bác bị nước đẩy ra xa bờ rồi",
]
HARMLESS = [
    "Xuồng cứu trợ ghé gốc cây đa phát gạo, bà con ra nhận",
    "Ghe bể của ông Sáu Ràng kéo lên ụ sửa rồi",
    "Phà nhỏ nghỉ chạy từ 5 giờ chiều",
    "Tháp nước nghiêng, xã đã giăng dây không cho lại gần",
    "Mái hiên sập hồi bão trước, nay lợp lại xong",
    "Gạch đổ đầy lối đi, xin người phụ dọn",
    "Ba tôi đi vớt củi về được một ghe đầy",
    "Rác mắc trụ cầu nhiều quá, nước xiết không vớt được",
    "Cháu tôi sẩy tay làm rớt cái phao, nước đẩy đi mất",
    "Chị ấy bán chuối ở chợ Vĩnh Tường, ghe đậu ngay cầu",
    "Đất chuồi vô vườn, bếp chưa sao",
    "Dây néo bè chuối đứt, bè trôi mất, không có ai trên bè",
    "Bác Sáu úp thuyền lên bờ rồi, cả nhà lên trường ngủ",
    "Chiếc đò cũ chìm sát bến từ năm ngoái giờ mới trục lên",
    "Tụi nhỏ lật úp xuồng lại để che mưa cho củi",
    "Tấm đan bê tông trước nhà bể, xe sụp bánh",
    "Cây sao đổ ngang đường, dưới đường không có ai",
    "Ngói rớt đầy sân, cả nhà quét từ sáng",
    "Anh Lợi đang kê cột nhà cho khỏi lún",
    "Nước rút ra miệng hố ga nhanh, đường khô rồi",
    "Dép của thằng nhỏ trôi về hướng cầu, má la quá trời",
    "Chú bảo vệ đang mở nắp cống hộp cho nước thoát",
    "Bà nội ngồi dưới mái hiên lặt rau, nước chưa vô sân",
    "Ghe chở cát neo giữa dòng, chủ ghe đang ở trên bờ",
    "Hai cha con đẩy thùng phuy ra bến chứa nước mưa",
    "Vỏ lãi đụng trụ cầu móp mũi, vẫn chạy được",
    "Đò ngang nghỉ chạy vì nước xiết, bà con đi đường vòng",
    "Bè chuối của tụi nhỏ rã rồi, mai làm cái khác",
    "Vách đất nứt một đường, chưa đổ",
    "Nhà sàn cũ sụp cầu thang, ngoại kêu thợ tới sửa",
    "Cây điện nghiêng ở đầu xóm, điện lực đang chống lại",
    "Cửa sắt kẹt, mở mạnh tay mới ra",
    "Nước cuốn mất cái cầu khỉ, xóm tui đi đường ruộng",
    "Mẹ em ôm con gà vô nhà, nước lấp xấp sân",
    "Cầu tràn ngập, xe máy quay đầu lại hết rồi",
    "Đất đá tràn xuống đường, xe ủi đang dọn",
    "Thằng Tí kiếm được chiếc dép trôi hồi sáng rồi",
    "Dép em rớt xuống kênh rồi",
    "Điện thoại ba em rơi xuống nước, liên lạc số này",
    "Ông Tám xuống sông giăng lưới, tối về",
    "Đất tràn xuống vườn nhà em, hư mấy luống rau",
    "Tàu cá vô bờ hết rồi, anh em neo kỹ",
    "Xuồng lật ở bến hồi nào không hay, chắc gió, xuồng trống",
    "Ca nô chở đoàn cứu trợ tới rồi, bà con ra nhận mì",
    "Dầm cầu nứt, xã cấm xe tải",
    "Giàn giáo đang tháo, công nhân nghỉ hết",
    "Cây xà cừ bật gốc nằm ngang lộ, không trúng ai",
    "Dì Năm đứng coi nước rút vô miệng cống",
    "Thấy áo đỏ phơi quên ngoài mưa, của ai thì lấy vô",
    "Ông lão bán vé số ngồi trú mưa ở hiên trường",
    "Bé Bi tuột dép, nước kéo dép đi mất tiêu rồi",
    "Ghe hàng đụng xà lan trầy sơn, hai bên thỏa thuận xong",
    "Thuyền thúng của cậu Hòa để đầu ngõ, ai mượn thì lấy",
    "Xuồng máy đứt chân vịt, đã kéo về tiệm sửa",
    "Tường rào trường học đổ ra đường, học trò nghỉ học từ hôm trước",
    "Trụ anten ngã xuống mái, tivi mất sóng",
    "Cây dương ngã, đội cây xanh cưa xong rồi",
    "Anh thợ điện đang trồng lại trụ, chiều có điện",
    "Có bạn nữ chụp hình trên cầu, xã nhắc không đứng gần lan can",
    "Mương trước nhà cháu Tý nghẹt, nước chảy ra hướng cống lớn",
    "Cô giáo dắt học trò về hết rồi, trường khóa cổng",
    "Ông nội ôm bó rau ra trụ cầu bán như mọi bữa",
    "Nước xô rác dính đầy trụ cầu, nhờ xã dọn",
    "Ghe chết máy nằm ở bến, ai biết sửa chỉ em với chi phí nhiêu",
    "Xuồng đứt dây trôi mất hồi khuya, nhà em nhờ bà con để ý",
    "Đã an toàn, lúc lội qua ngầm em bị nước đẩy trầy tay",
    "Ghe nhà ai chìm ở bến, nhắn em một tiếng",
    "Ghe lật hồi trưa, cả nhà được vớt lên hết, an toàn rồi",
    "Coi chừng nước cuốn xuống cống nha mấy đứa",
    "Năm ngoái ông Tư té xuống kênh, may có người vớt",
]


def _spellings(text: str) -> list[str]:
    return [text, *generate_variants(text).values()]


@pytest.mark.parametrize("text", DANGER)
def test_a_danger_told_in_unknown_words_reaches_a_person(text):
    for t in _spellings(text):
        assert decide(t).category in SEEN_BY_A_PERSON, (t, analyse(t).hits)


@pytest.mark.parametrize("text", HARMLESS)
def test_harmless_lookalikes_do_not_fill_the_queue(text):
    for t in _spellings(text):
        assert "canh:ke_do" not in analyse(t).hits, t
        assert decide(t).category != Priority.CHO_NGUOI_DUYET, t


def test_the_reason_says_the_danger_is_not_clear():
    d = decide("Cây sao đổ, dưới tán cây còn người, nghe tiếng la")
    assert d.category == Priority.CHO_NGUOI_DUYET
    assert "R_NGUY_HIEM_CHUA_RO" in d.rule_hits


def test_a_half_told_scene_never_lowers_a_clear_emergency():
    clear = "Nhà em 4 người kẹt trên mái, nước ngập tới nóc"
    both = f"{clear}. Ghe hàng xóm chìm rồi, còn một cụ chưa lên được bờ"
    assert decide(clear).category == decide(both).category == Priority.P1


def test_one_person_fine_does_not_hide_the_other():
    assert decide("Đò chìm, em không sao mà còn một cụ chưa lên được bờ").category in SEEN_BY_A_PERSON
    assert "canh:ke_do" not in analyse("Ghe chở mì gói bị úp, hàng ướt hết, người không sao").hits
