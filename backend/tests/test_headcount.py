"""Số người kể theo quan hệ hay cộng hai nhóm (F07 T054): bộ đề xuất đội giữ chỗ theo số này, chưa rõ thì chỉ giữ một chỗ."""

import pytest

from cuunan.extraction.rules import analyse

GROUPS = [
    ("2 me con dang ngoi tren mai nha", 2),
    ("hai mẹ con kẹt trên gác lửng", 2),
    ("hai ông bà ngoài 80 tuổi đang bám trên mái tôn", 2),
    ("2 ong ba 82 voi 85 tuoi liet giuong", 2),
    ("cuu tui voi, nuoc len toi tra roi, 3 me con", 3),
    ("Nhà có hai má con, khu phố 5", 2),
    ("bốn mẹ con em đang ở trên mái", 4),
    ("ba chị em ngồi trên giường tầng", 3),
    ("Ở thôn 5, 2 mẹ con tôi kẹt trên mái", 2),
    ("còn hai mẹ con trên gác", 2),
    ("hai vợ chồng già không leo lên gác được", 2),
    ("Tụi em sinh viên trọ ở Vỹ Dạ, 8 đứa, dồn hết lên gác", 8),
    ("Dãy trọ 12 sinh viên hết nước uống, nước ngang cửa sổ", 12),
    ("we are 2 tourists upstairs, water inside the ground floor", 2),
]
SUMS = [
    ("nha co 3 nguoi va 1 em be 6 thang, nuoc toi mai", 4),
    ("nhà có 3 người với một em bé", 4),
    ("3 người nhà em với 2 khách Tây ở trên lầu", 5),
    ("nhà 2 vợ chồng với ba tui 78 tuổi, đã lên gác lửng", 3),
    ("hai vo chong voi dua con 3 thang, nha tret", 3),
    ("Nhà 2 vc với bé 5 tuổi", 3),
    ("còn 18 em học sinh với 3 thầy cô", 21),
    ("2 người lớn, 3 trẻ em trên mái nhà", 5),
    ("2 nguoi lon 1 em be ket tren gac", 3),
    ("Vợ chồng anh em với 2 cháu nhỏ và ông bà nội kẹt trên mái", 6),
    ("2 vợ chồng và bà cụ 80 tuổi kẹt trên gác", 3),
    ("2 vo chong va ba cu 80 tuoi ket tren gac", 3),
    ("Mẹ tôi 80 tuổi cùng 3 người nữa kẹt ở nhà", 4),
]
NOT_A_SUM = [
    ("nhà có 3 người trong đó có 1 em bé", 3),
    ("nhà 5 người gồm 2 trẻ em và 1 cụ già", 5),
    ("nhà có 4 người, có 1 em bé 6 tháng", 4),
    ("nhà 4 người và bà cụ 80 tuổi kẹt trên gác", 4),  # có thể đã tính bà cụ: giữ số người gửi nói
    ("nha tren mai da xuong ghe du 6 nguoi, hai dua nho ngu ngon", 6),
    ("Hai người, một người ôm được trụ điện", 2),
    ("nhà 5 người và 2 con chó trên mái", 5),
    ("nhà 3 người với 1 chiếc ghe thủng", 3),
    ("3 người với bà con hàng xóm đang chờ", 3),
    ("nhà tôi 4 người và 2 nhà bên cạnh ngập", 4),
]
UNKNOWN = [
    "nhà có 2 cháu nhỏ, nước ngang ngực",  # còn người lớn, không biết mấy người: không báo thiếu như thể đã đủ
    "bọn chị em tụi mình ở trên gác",
    "bon chi em o tren gac",
    "phía sau mẹ con em nước lên",
    "phia sau me con em nuoc len",
    "bà nằm, mẹ con em bồng không nổi",
    "ba nam me con em bong khong noi",
    "nước ngập 2 ngày rồi, mẹ con em hết gạo",
    "ba má tui ở Hòa An không liên lạc được",
    # tên gọi theo thứ tự sinh, số thôn, và "ba" là cha: con số không đếm người
    "nhà ông Bảy vợ chồng già kẹt trên gác",
    "nha ong Bay vo chong gia ket tren gac",
    "chị Hai mẹ con đang ở trên mái",
    "chú Tám anh em trong nhà kẹt hết",
    "nha o thon 5 me con toi ket tren mai",
    "ở khu phố 4 chị em tôi trên gác",
    "xom 3 ong ba gia khong ai dua di",
    "tầng 2 vợ chồng em đang đứng",
    "ba mẹ con đang kẹt trên gác, con ở Sài Gòn",
    "ba ma con ket tren gac, con o Sai Gon",
    "bà chị em đang kẹt trên mái",
    "ba chi em dang ket tren mai",
    "mấy năm anh em không gặp, giờ nước lên",
    "mọi người ơi giúp chị em với",
]


@pytest.mark.parametrize(("text", "people"), GROUPS + SUMS + NOT_A_SUM)
def test_people_are_counted_as_said(text: str, people: int):
    assert analyse(text).people_count == people


@pytest.mark.parametrize("text", UNKNOWN)
def test_a_count_nobody_gave_stays_unknown(text: str):
    assert analyse(text).people_count is None
