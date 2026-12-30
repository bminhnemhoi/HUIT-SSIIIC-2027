"""F07 T055: "hết thuốc" chỉ là cấp cứu khi là thuốc sống còn, hoặc người bệnh mạn tính đang có triệu chứng (Vai A quyết 25/12 và 30/12/2026).

Mỗi nhóm trong ``READINGS`` là một cách bản đầu đọc sai, tìm ra khi cho một người đọc khác cố bác bỏ nó (30/12/2026)."""

from collections import Counter
from pathlib import Path

import pytest
import yaml

from cuunan.domain.enums import Channel, Hazard
from cuunan.extraction.medicine import read_supply
from cuunan.extraction.rules import analyse

VITAL = [
    "Mẹ tôi hết insulin từ sáng",
    "má em tiểu đường, insulin hết 2 ngày nay rồi",
    "tủ lạnh hư nên mấy cây insulin hỏng hết, ba em chích ngày 3 lần",
    "không còn lọ insulin nào hết, mẹ em chích mỗi ngày",
    "mẹ tôi tiểu đường không có insulin hai ngày rồi",
    "con em hen suyễn, thuốc xịt hết từ tối qua",
    "bé bị suyễn, bình xịt trôi mất theo nước lũ rồi",
    "con be bi suyen, het thuoc xit tu hom qua",
    "con trai bị động kinh, hết thuốc 2 hôm nay",
    "anh em bi dong kinh, thuoc uot het roi",
    "bố em bệnh tim, hết thuốc tim ba hôm rồi",
    "Ngoại bị bệnh tim. Thuốc hết từ hôm kia. Nhà ngập",
    "ba toi benh tim het thuoc uong 3 ngay nay",
    "ông nội suy tim, thuốc uống hết từ hôm qua",
    "ba em đặt stent tim mà hết thuốc chống đông",
    "mẹ ghép thận, hết thuốc chống thải ghép",
    "nhà em có người lọc màng bụng, hết dịch lọc rồi",
    "ông cụ thở oxy, bình oxy hết rồi",
    "ông thở oxy tại nhà, sắp hết oxy rồi",  # riêng ôxy: sắp hết đã là cấp cứu
    "binh oxy con duoc 1 tieng nua la het",
    "my dad is diabetic and we are out of insulin",
]
GETTING_WORSE = [
    "bà hết thuốc huyết áp từ hôm kia, giờ choáng, đau ngực",
    "bà tiểu đường hết thuốc 3 ngày, giờ chóng mặt, tê chân",
    "mẹ em cao huyết áp hết thuốc, sáng giờ đau đầu, hoa mắt",
    "me toi tieu duong het thuoc may hom nay roi, nghe ba noi trong nguoi met",
]
CAN_WAIT_HOURS = [
    "nhà hết thuốc rồi, xin giúp với",
    "bà ngoại hết thuốc huyết áp, xin ai tiếp tế",
    "mẹ em cao huyết áp hết thuốc, vẫn khỏe",
    "bac bi tieu duong het thuoc",
    "Ông ngoại bị lao đang uống thuốc theo đợt, thuốc hết rồi",
    "bà bị khớp hết thuốc giảm đau",
    "hết thuốc nhỏ mắt với băng gạc",
    "chỗ em hết gạo, hết mì, hết thuốc hạ sốt",
    "ba em bệnh tim, nhà hết thuốc cảm cho mấy đứa nhỏ",
    "Em bị tâm thần, hết thuốc thì la hét, nhà ngập",
    # chưa hết
    "insulin còn 2 ngày, xin tiếp tế trước khi hết",
    "xin insulin cho mẹ em, còn đủ mai",
    "thuốc tim của ba gần hết rồi",
    "nhà hết điện nên sợ insulin hư, mẹ em còn 3 ống",
    "Dì tôi bị suyễn, lọ xịt sắp hết, giờ vẫn thở được",
    # kho hết hàng, chưa nói tới một người bệnh nào
    "trạm y tế xã hết insulin, cần chở thêm",
]
NOT_OUT_OF_MEDICINE = [
    "Thằng này hết thuốc chữa rồi",
    "hết thuốc lá rồi anh em ơi",
    "hết thuốc xịt muỗi rồi ai có không",
    "bé nhà em hen suyễn, thuốc xịt còn, xin thêm khẩu trang",
    "có đoàn phát thuốc tim, insulin miễn phí ở trạm xá",
    "nước ngập 1 mét, xóm em ổn",
]


LIFE, UNSURE, SHORT, NONE = "P1", "nguoi", "P2", "-"
READINGS = {
    # "còn" gõ có dấu, tên thuốc gõ không dấu, "của con em" không phải "còn"
    "con_va_còn": [
        ("mẹ tôi không còn insulin", LIFE),
        ("ngoại hết thuoc tim rồi", LIFE),
        ("ba em het thuoc tim roi", LIFE),
        ("thuốc động kinh của con em hết rồi, tiệm thuốc ngập", LIFE),
        ("thuốc tim của ông ngoại em ở nhà hết rồi", LIFE),
    ],
    "goi_bang_ten": [
        ("mẹ hết Lantus từ sáng", LIFE),
        ("bé nhà em hết Ventolin rồi", LIFE),
        ("ba em uống Sintrom mà hết 2 hôm nay", LIFE),
        ("ngoại hết metformin rồi, ngập không mua được", SHORT),
        ("ba em hết Concor, vẫn khỏe", SHORT),
        ("ba em suy tim hết Concor", LIFE),
    ],
    # thuốc ở vế này, chữ hết ở vế sau; nhiều thuốc trong một tin
    "noi_hai_ve": [
        ("xin insulin cho ba em, nhà hết từ hôm qua rồi", LIFE),
        ("Cần gấp Insulin R và NPH cho mẹ em, trong nhà không còn lọ nào", LIFE),
        ("Thuốc của bà còn, của ông thì hết từ sáng qua. Ông bị tiểu đường phải chích insulin", LIFE),
        ("mẹ em hết metformin, insulin từ hôm qua", LIFE),
        ("Hết pin rồi, thuốc tim của ba còn nhiều", NONE),
        ("thuốc tim má có rồi mà gạo hết", NONE),
    ],
    "cach_noi_mat_thuoc": [
        ("cạn insulin rồi, ông ngoại chích mỗi ngày", LIFE),
        ("nước cuốn mất bịch thuốc tim của ba", LIFE),
        ("mấy cây insulin bị hư do mất điện", LIFE),
        ("em lọc màng bụng tại nhà, còn đúng túi dịch cuối đã dùng tối qua", LIFE),
        ("ba xài Seretide mà xịt không ra gì nữa", LIFE),
    ],
    "da_co_nguoi_dua_toi": [
        ("Hôm qua hết insulin, sáng nay chú công an đem tới rồi", NONE),
        ("Hôm qua hết insulin mà hồi sáng mua được rồi", NONE),
        ("mẹ em hết insulin, nước ngập chưa đi mua được", LIFE),
        ("mẹ em hết insulin, em gửi vị trí rồi", LIFE),
        ("đoàn phát gạo rồi mà mẹ em hết insulin", LIFE),
        ("mẹ em hết insulin, mì thì xin được rồi", LIFE),
        ("Má em hết insulin rồi ai còn cho em xin một ít được không", LIFE),
    ],
    "chua_het": [
        ("đừng để hết thuốc tim nha má", NONE),
        ("ai hết insulin thì ra trạm y tế nhận", NONE),
        ("Ai hết thuốc xịt hen thì qua nhà em lấy, em còn dư 2 bình", NONE),
        ("insulin của má còn xài được vài bữa nữa, nhờ mua thêm", SHORT),
        ("mất điện rồi, sợ insulin trong tủ lạnh bị hư", SHORT),
        ("Insulin nhà mình hết chưa ạ", NONE),
    ],
    "chu_het_khac_nghia": [
        ("Mua insulin hết 300 ngàn một hộp", NONE),
        ("Hết mưa ra lấy thuốc tim cho ba nha con", NONE),
        ("Đội em phát hết insulin cho bà con rồi", NONE),
        ("Nước rút hết rồi, thuốc tim của nội để trên gác không bị ướt", NONE),
        ("Thuốc tim hết hạn thì đem bỏ, nhà có hộp mới rồi", NONE),
        ("Con mèo nhà em bị hen, thuốc xịt hết rồi", NONE),
        ("het thuoc tim xu ly nuoc gieng roi", NONE),
        ("Quần áo ướt hết thuốc tim của nội vẫn khô", NONE),
        ("Trên phim có ông hết thuốc tim nằm ôm ngực, coi mà sợ", NONE),
        ("Xóm tôi không ai cần ôxy hay insulin, chỉ cần nước uống", NONE),
    ],
    "noi_cung_cap": [
        ("Nhà thuốc ngoài chợ hết thuốc xịt hen, chưa nhập được hàng", SHORT),
        ("Trạm y tế hết insulin mà mẹ em ở nhà cũng hết từ sáng rồi", LIFE),
        ("trạm ơi ba em hết insulin", LIFE),
        ("cả xóm hết thuốc, có ông bệnh tim nhưng thuốc của ổng còn đủ dùng cả tháng", SHORT),
    ],
    "oxy": [
        ("bình ôxy còn 30 phút, ông nội xơ phổi", LIFE),
        ("ông nội thở máy tạo ôxy mà máy hư rồi", LIFE),
        ("nhà không ai cần ôxy", NONE),
        ("Bà thở đều rồi, không cần ôxy nữa", NONE),
        ("Trạm y tế xã cần thêm bình ôxy dự phòng, chưa có ca nào", SHORT),
        ("Ao tôm hết oxy, tôm nổi đầu đỏ ao", NONE),
        ("ông nội cần ôxy gấp, xe chưa vào được", LIFE),
        ("me em can oxy gap", LIFE),
        ("bình ôxy dự phòng ở nhà văn hóa hết rồi, nhờ chở thêm", SHORT),
    ],
    "lo_buoi_dieu_tri": [
        ("chồng em chạy thận mà lỡ 2 buổi rồi do ngập đường", LIFE),
        ("Chồng em chạy thận mà bệnh viện bị ngập nên dời lịch, giờ trễ 3 ngày rồi", LIFE),
        ("ba em phải tiêm insulin mà 2 ngày nay chưa được tiêm", LIFE),
        ("tuần sau mẹ em mới chạy thận, giờ vẫn khỏe", NONE),
        ("ba em chạy thận vẫn đều, chưa lỡ buổi nào", NONE),
    ],
    # Vai A 30/12: mơ hồ mà nghe nặng thì P1; để quên mà quay lại lấy được thì P2
    "vai_a_30_12": [
        ("chồng em suy thận, hết thuốc 2 ngày", LIFE),
        ("ba em tiểu đường hết thuốc chích", LIFE),
        ("mẹ em ghép gan, hết thuốc rồi", LIFE),
        ("em để quên thuốc tim của ba ở nhà", SHORT),
        ("nhà ngập, ba em để quên thuốc tim ở nhà, nhờ ai ghé lấy giùm", SHORT),
        ("đi sơ tán bỏ quên thuốc xịt hen ở nhà, giờ con không có mà xịt", LIFE),
    ],
    "trieu_chung": [
        ("Bà hết thuốc huyết áp, tay chân tê, mắt mờ, nói khó", LIFE),
        ("Ông hết thuốc huyết áp 1 ngày, hỏi thì nói không choáng, không nhức đầu, không tê tay chân", SHORT),
        ("Nhà nội ở Phù Mỹ hết thuốc huyết áp, cần xin vài vỉ", SHORT),
        ("Ba em hết thuốc huyết áp, cả nhà nôn nóng chờ ghe vô", SHORT),
        ("ba em cao huyet ap het thuoc 2 ngay, khong choang khong nhuc dau", SHORT),
        ("Nhà em ở Cần Thơ ngập 40 phân, bà em hết thuốc huyết áp, bà vẫn khỏe", SHORT),
        ("Má em hết thuốc huyết áp, gọi xã không trả lời, má vẫn khỏe", SHORT),
    ],
    # chấm trên tin của người viết mới (30/12/2026): 24 trên 100 ca cấp cứu còn sót, đây là các kiểu đã sót
    "noi_bang_hinh_anh": [
        ("Thuốc động kinh Keppra của bé Su uống liều chót hồi sáng, tối nay là không có gì uống", LIFE),
        ("Ông nội đang thở ôxy bình, kim đồng hồ xuống vạch đỏ rồi", LIFE),
        ("mấy cây bút insulin của ông xã em ngâm nước lũ, sáng nay đục ngầu, không dám chích", LIFE),
        ("Bố em bị phổi tắc nghẽn, ống Seretide đếm về số 0 từ sáng rồi", LIFE),
        ("em tiểu đường tuýp 1, tối nay không còn gì để tiêm", LIFE),
        ("Ba em mổ thay van tim, liều cuối uống hôm kia rồi", LIFE),
        ("Hiện tại nhà em không ai đau ngực khó thở gì hết, chỉ hết thuốc huyết áp của ông thôi", SHORT),
        ("ba em hết thuốc huyết áp, ba không đau bụng, không sốt, đi lại bình thường", SHORT),
        ("vỉ thuốc động kinh của cháu rỗng trơn từ hôm kia", LIFE),
        ("bút insulin của mẹ em ướt nhẹp mà chưa sao, mẹ vẫn chích được", NONE),
        ("còn viên Sintrom cuối cùng để sáng mai uống, nhờ mua thêm", SHORT),
    ],
    "van_khoe_khong_lam_co_thuoc_lai": [
        (
            "Dịch lọc màng bụng của anh tôi hôm qua xài bịch cuối cùng, xe hàng không vô được. Ảnh vẫn tỉnh táo nói chuyện",
            LIFE,
        ),
        ("bố tôi tiêm tiểu đường mà mấy hôm nay không còn mũi nào, ông cụ bảo vẫn khỏe", LIFE),
    ],
    "khong_quay_lai_lay_duoc": [
        ("nhà ngập, ba em để quên thuốc tim ở nhà", LIFE),
        ("ba em để quên thuốc tim ở nhà, lát nữa mới về", SHORT),
        (
            "bỏ quên bịch thuốc động kinh của con gái ở nhà, giờ nhà ngập tới nóc rồi không về lấy được nữa",
            LIFE,
        ),
        ("thuốc tim ông để dưới nhà cũ, hồi hôm chạy gấp không kịp cầm, giờ hết đường quay lại", LIFE),
    ],
    # thuốc cất trong một vật, vật đó trôi, sập: không chắc thuốc còn hay mất, người trực gọi lại
    "khong_chac_mat_gi": [
        ("insulin của má cất trong cái tủ ở dưới nhà, cái tủ trôi theo nước ra sông", UNSURE),
        ("thuốc động kinh của con em để trong cặp, cặp thì cuốn theo dòng nước", UNSURE),
        ("ba em xài insulin, sáng nay nước vô, trôi đồ đạc lung tung", UNSURE),
    ],
    "chuyen_khac": [
        ("Phát miễn phí bình xịt hen cho người bệnh tại trạm, số lượng có hạn, hết sớm nghỉ sớm", NONE),
        ("Kho nhà ngập, 3 thùng thuốc trừ sâu trôi hết rồi, bà con đừng vớt", NONE),
        ("Em còn dư 2 hộp Panadol với ít thuốc ho, nhà nào cần thì qua lấy", NONE),
        ("Hồi sáng tôi nhắn xin insulin cho má, giờ đội đã đem tới 2 lọ rồi, cảm ơn xã", NONE),
        ("Tối coi lại clip lũ năm ngoái, đoạn ông cụ hết thuốc hen mà đội cứu hộ tới kịp", NONE),
    ],
    # chấm trên tin của người viết mới lần hai (30/12/2026): các kiểu còn sót
    "noi_bang_hinh_anh_2": [
        ("Mạ tui bị mạch vành. Mấy viên ngậm dưới lưỡi hết sạch rồi", LIFE),
        ("Ông nhà tôi chích thuốc đường ngày hai mũi. Nay còn cái vỏ không", LIFE),
        ("con bé nhà mình hen từ nhỏ, ventolin xịt nốt nhát cuối hồi sáng rồi", LIFE),
        ("Bịch nước để lọc bụng của ba hết rồi, mỗi ngày ba thay bốn bịch", LIFE),
        ("bác uống đê pa kin cho khỏi giật, lũ cuốn cả cái túi, từ sáng chưa có viên nào", LIFE),
        ("cây bút chích tiểu đường của ba bấm không ra giọt nào nữa", LIFE),
        ("Tôi báo mua được thuốc tim cho má là nhầm. Má vẫn chưa có viên nào uống từ hôm qua", LIFE),
        ("Ông hết viên huyết áp ba bữa. Sáng nay choáng, đứng dậy là xiêu vẹo", LIFE),
        ("Hộp thuốc huyết áp của bà giờ còn mỗi cái vỏ. Bà vẫn khỏe", SHORT),
        ("bút insulin của ba em xài được tầm 3 bữa nữa thôi, xin thêm 1 cây", SHORT),
        ("con gì cắn vô chân nó, chảy chút máu", UNSURE),
        ("Sintrom của má tui đếm lại còn 4 viên", SHORT),
        (
            "Thuốc động kinh của cháu tôi đếm lại còn 6 viên, ngày uống 2 viên, cần có thêm trước thứ bảy",
            SHORT,
        ),
        ("em bỏ quên lọ thuốc co giật của cháu ở nhà, đường về còn khô, tí nữa chạy về lấy", SHORT),
        ("thuốc chống co giật của con em còn đủ một tháng", NONE),
        ("Thuốc chống co giật của con em á. Mất nguyên bọc lúc cả nhà leo lên mái", LIFE),
        ("Bão sắp vô, bà con nhớ gói sẵn thuốc tim, để chỗ cao nghe", NONE),
        ("bệnh lao phải uống đủ cữ mà sáng nay dốc cái bọc ra không còn viên nào", SHORT),
        ("thuốc của ba còn đủ 2 tuần nữa lận, không cần gửi thêm đâu", NONE),
    ],
    "lich_chay_than": [
        (
            "Lịch của em là thứ 3, 5, 7 trên khoa thận nhân tạo. Thứ 5 đò không chạy, thứ 7 cũng không chạy",
            LIFE,
        ),
        ("Ba tui chạy thận hai tư sáu. Bữa ni thứ sáu mà nước chảy xiết không qua nổi cầu", LIFE),
        ("Toi loc mau tren benh vien huyen. Lo hai buoi roi", LIFE),
    ],
    "tuong_mat_ma_con": [
        ("Tưởng nước cuốn mất túi thuốc động kinh của em gái, ai dè nó nằm dưới đáy ba lô", NONE),
        ("Tưởng còn insulin, hóa ra hết sạch từ hôm qua", LIFE),
        ("bình ôxy của ông sắp cạn, đội xuồng đã đưa 2 bình mới tới lúc 14h30", NONE),
        ("Năm 2020 lũ lớn, bà cụ hết thuốc tim. Giờ kể lại cho các cháu nghe thôi", NONE),
    ],
    # ``settled``: mốc thời gian và lời "đã ổn" không được xóa lời báo hết
    "chuyen_cu": [
        ("mẹ em hết insulin từ tuần trước", LIFE),
        ("ba em đặt stent năm ngoái, hết thuốc chống đông rồi", LIFE),
        ("mẹ hết insulin rồi mọi người ơi bà con cho em xin với ạ", LIFE),
        ("Dạ cho em hỏi trạm y tế, ba em hết insulin rồi ạ", LIFE),
        ("Ba em khó thở quá. Dạ cho em hỏi trạm y tế ở đâu ạ", LIFE),
        ("me e het insulin r ai con cho xin dc k", LIFE),
        ("bé sốt, cứng cổ", LIFE),
        ("mẹ em hết insulin hai hôm rồi, giờ vẫn khỏe", LIFE),
    ],
}


def _level(f) -> str:
    if Hazard.CAP_CUU_Y_TE in f.hazards:
        return LIFE
    return UNSURE if f.life_threat_unclear else SHORT if f.needs_care else NONE


def _emergency(text: str) -> bool:
    return Hazard.CAP_CUU_Y_TE in analyse(text).hazards


@pytest.mark.parametrize("text", VITAL + GETTING_WORSE)
def test_running_out_of_vital_medicine_is_an_emergency(text):
    assert _emergency(text)


@pytest.mark.parametrize("text", CAN_WAIT_HOURS)
def test_other_medicine_needs_someone_within_hours_but_is_not_an_emergency(text):
    findings = analyse(text)
    assert Hazard.CAP_CUU_Y_TE not in findings.hazards
    assert findings.needs_care  # sàn P2: không rơi xuống P3


@pytest.mark.parametrize(("text", "level"), [c for group in READINGS.values() for c in group])
def test_each_way_of_saying_it_is_read_as_meant(text, level):
    findings = analyse(text)
    assert _level(findings) == level


@pytest.mark.parametrize(
    ("text", "level"),
    [
        ("Ba em khó thở, nhà không có gì ăn, ở xã Hòa Thịnh", "P1"),
        ("ba em khó thở quá ai còn cho em mượn bình oxy với, ở xã Hòa Thịnh", "P1"),
        ("Gạo hay mì loại nào có cũng được ạ, nhà ở xã Hòa Thịnh", "P3"),
    ],
)
def test_neighbouring_misreadings_found_with_the_medicine_ones(center, text, level):
    assert center.ingest(text, Channel.WEB).priority == level


SIGNS_ONCE_MISSED = [
    "Có bác trai ôm ngực vã mồ hôi, đau lan ra cánh tay",
    "Bố tôi từ sáng nói năng cứ ngọng ngọng, tay phải cầm cái bát cũng rơi",
    "Vợ em bầu 8 tháng, hôm qua ra chút máu rồi ngưng, giờ ra lại nhiều lắm ướt hết hai cái khăn",
    "Chị Duyên mới sinh được 5 ngày, máu ra ướt mấy cái khăn chưa cầm",
    "Nay chú mệt lả, hỏi gì cũng ừ ừ rồi nhắm mắt",
    "Anh rể đụng dây điện vẫn nằm dưới nền, kêu không ừ hử gì",
    "uống thuốc rồi mà con em vẫn co giật",
    "ran luc cuop can vo tui o mat ca luc bat ca ngoai ruong, sung len toi goi roi",
    "Chú Tư bị con gì phập một phát vô mu bàn chân, có hai dấu răng, giờ sưng lên tới gối",
    "Ba ôm ngực, mồ hôi ướt áo, mặt tái mét",
    "Ba hộ chạy máy phát điện trong nhà đóng kín cửa, hai người nằm gục không trả lời, một người ói với nhức đầu dữ",
]
SOUNDED_LIKE_ONE = [
    ("Em giẫm phải cái đinh gỉ, cho hỏi ở đâu tiêm được uốn ván", True),
    ("Dấu hiệu đột quỵ là gì vậy ạ, em muốn biết để canh chừng ba mẹ", False),
    ("Thôn Đoài báo cáo: 42 hộ ngập, không ai bị thương, không có ca cấp cứu", False),
    ("Bé Cún khỏi hẳn rồi, cảm ơn các cô hỏi thăm", False),
    ("nha toi bi ngat tu 5h chieu toi gio, ca xom toi thui, dien luc bao may gio dong lai", False),
    ("Tưởng ông bị đột quỵ, ai dè ông ngủ say", False),
    ("Tưởng bé co giật, hóa ra bé rùng mình vì lạnh thôi", False),
    ("Em xin ít bạt che chỗ mái dột thôi", False),
    ("nhìn giá rau mà em muốn lên cơn đau tim tại chỗ", False),
    (
        "Con bò cái nhà tui đang chuyển dạ mà chuồng ngập ngang bụng, xin hai ba người phụ dắt nó lên đê",
        False,
    ),
    ("DIỄN TẬP 14h: giả định ấp 5 có một người bất tỉnh, gãy chân do sập nhà. Không có ai bị thật", False),
    ("Bác bảo vệ giẫm phải đinh gỉ, máu cầm rồi, chưa chích uốn ván, hỏi chỗ nào còn tiêm được", True),
    ("Vết mổ ruột thừa của anh tôi năm ngày rồi chưa ai thay băng", True),
]


@pytest.mark.parametrize("text", SIGNS_ONCE_MISSED)
def test_signs_the_blind_writers_used_and_the_rules_had_missed(text):
    assert _emergency(text)


@pytest.mark.parametrize(("text", "care"), SOUNDED_LIKE_ONE)
def test_words_that_sounded_like_an_emergency(text, care):
    findings = analyse(text)
    assert Hazard.CAP_CUU_Y_TE not in findings.hazards
    assert findings.needs_care == care


@pytest.mark.parametrize(
    "text",
    [
        "Lịch chạy thận của mẹ tôi là sáng thứ 3, hôm đó đường vào viện ngập nên nghỉ, tới hôm nay là trễ 2 buổi rồi",
        "Buổi lọc máu 5h sáng mai của anh Quý mà cầu treo đóng rồi, xe cứu thương nói không vào được",
        "Máy tạo oxy của ba tôi bị chập do nước vô, ba đang thở bằng cái máy đó đó",
        "Nhà ông Đợi có cái máy tạo ôxy cắm cho ông nằm thở ngày đêm, chập điện cháy bo mạch hồi trưa",
        "Thuốc tim của ba con để ở nhà cũ, đường qua đó ngập sâu không về lấy được",
        "Chú Ba quên hộp thuốc xịt phổi tắc nghẽn ở nhà, mà nhà chú ngập lút cửa sổ, không ai vô lấy được",
        "Anh Tuấn không phải cảm xoàng, bệnh viện nói suy thận từ năm ngoái, mà giờ thuốc hết sạch",
    ],
)
def test_ways_of_saying_it_met_in_the_fourth_blind_set(text):
    assert _emergency(text)


def test_medicine_brought_home_by_the_family_is_no_longer_an_emergency():
    assert not _emergency(
        "ông Khương hôm qua báo hết insulin thì sáng nay con trai đã đem về 3 bút tiêm, ông tiêm rồi"
    )


def test_the_development_set_keeps_its_level():
    """1.950 tin đã dùng để viết luật: số ở đây chỉ để không ai làm hỏng lại, không phải độ chính xác."""
    path = Path(__file__).resolve().parents[2] / "eval" / "cases" / "het-thuoc.yaml"
    table = Counter()
    for case in yaml.safe_load(path.read_text(encoding="utf-8")):
        table[case["vars"]["nhu_cau"], _level(analyse(case["vars"]["text"]))] += 1
    assert table["P1", LIFE] >= 891
    assert table["P1", SHORT] == table["P1", NONE] == 0
    assert table["khong", LIFE] <= 15
    assert table["P2", LIFE] <= 10
    assert table["P2", NONE] <= 25


@pytest.mark.parametrize("text", NOT_OUT_OF_MEDICINE)
def test_words_that_only_look_like_it_are_neither(text):
    findings = analyse(text)
    assert Hazard.CAP_CUU_Y_TE not in findings.hazards
    assert not findings.needs_care


@pytest.mark.parametrize(
    "text",
    [
        "mẹ em tiểu đường, hôm qua hết insulin nhưng xã đưa tới rồi",
        "thuốc tim ba em hết mà đã xin được thuốc rồi",
    ],
)
def test_medicine_already_delivered_is_no_longer_an_emergency(text):
    assert not _emergency(text)


@pytest.mark.parametrize(
    ("text", "level"),
    [
        ("Mẹ tôi hết insulin từ sáng, nhà ở xã Hòa Thịnh", "P1"),
        ("Bà ngoại hết thuốc huyết áp, nhà ở xã Hòa Thịnh", "P2"),
        ("Nhà hết thuốc rồi, ở xã Hòa Thịnh", "P2"),
    ],
)
def test_the_level_on_the_desk(center, text, level):
    assert center.ingest(text, Channel.WEB).priority == level


def test_a_long_message_is_read_quickly():
    import time

    for piece in (
        "hết gạo hết nước hết pin còn thuốc thì không biết đủ không ",
        "thuốc hết còn ",
        "chạy thận hết còn không ",
    ):
        start = time.perf_counter()
        read_supply(piece * 200)
        assert time.perf_counter() - start < 1.0, piece
