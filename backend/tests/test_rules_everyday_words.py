"""Lời nói thường ngày, thông báo đường sá, lời dặn và chuyện đã xong có cùng từ với tin gặp nạn (rà độc lập 24/12/2026).

Mỗi P1 giả lấy mất một đội. Mỗi nhóm đi kèm câu gặp nạn thật dùng đúng từ đó, để sửa chỗ này không làm bỏ sót chỗ kia. Câu do
đội viết cho kiểm thử, không chép từ kịch bản nào.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Hazard, Vulnerable
from cuunan.extraction.rules import analyse

MAC_KET, CAP_CUU, SAT_LO = Hazard.MAC_KET, Hazard.CAP_CUU_Y_TE, Hazard.SAT_LO


@pytest.mark.parametrize(
    "text",
    [
        # "bị cuốn", "bị trôi" mà không ai ở dưới nước
        "Phim hay quá em bị cuốn luôn, coi tới khuya",
        "em bi cuon vao game quen nau com",
        "Chị bị trôi mất tin nhắn, em gửi lại giúp nha",
        "me em bi troi 2 con heo, nguoi khong sao",
        "Ba em bị trôi mất chiếc ghe, nước còn ngoài đồng",
        # "trời" cùng dạng gấp với "trôi"
        "Xe khách ngừng chạy vì trời mưa to",
        "xe tai nghi chay do troi toi",
        # không thấy ai trả lời, không tìm được thợ: không phải mất người
        "Chưa thấy anh nào nói gì về điện",
        "chưa thấy chị trả lời về vụ gạo cứu trợ",
        "khong thay chau dau bung nua, cam on bac si",
        "Tìm không ra người sửa điện",
        "tim khong duoc nguoi cho do, ai biet chi giup",
        # "đi xuống" cùng dạng gấp với "đi xuồng"
        "anh em đi xuống chợ chưa về, ai gửi gì nhắn em",
        "chi di xuong bep chua quay lai",
        "Ba em đi ra đồng chưa về",
        # cao quá đầu người mà không phải nước
        "Cỏ ngoài ruộng mọc quá đầu người",
        "Rác chất cao hơn đầu người, mong xã dọn",
        # đường tránh, chỗ để xe
        "QL1 ngập đoạn cầu, không có đường tránh, xe quay đầu",
        "đường ngập, không có chỗ để xe tránh nước",
        # lời dặn, người đang làm việc trên cột điện hay trên mái
        "Nước ngập, bà con đừng chạm vào cột điện",
        "nuoc ngap, dung bam vao cot dien keo bi giat",
        "Nước ngập đường, không bám vào trụ điện",
        "Mưa ngập, công nhân điện lực đang leo lên trụ điện khắc phục sự cố",
        "Chồng em đang ở trên mái nhà lợp lại tôn",
        "Trộm phá mái tôn leo vào lấy đồ",
        "Trần đọng nước nên em đục trần cho thoát nước",
        # tới ngày mai
        "Đường ngập, học sinh nghỉ đến mai",
        "Nước ngập trạm biến áp, cúp điện tới mai",
        "nghỉ học tới mai vì sân trường ngập",
        "điện cúp tới mai, đường còn ngập",
        "Em bị cuốn vào công việc nên trả lời trễ",
        "Gạo nhà em còn ăn được tới mai",
        "Đường ngập, hàng để ở kho tới mai mới chở",
        "xem muc nuoc thi bam day",
        "Em nắm dây diều cho con chơi",
        "Không thấy chị đâu nên em về trước nha",
        "Các anh bám trụ suốt đêm với bà con vùng ngập",
        "Tường rào sập, em đang ở trong nhà nên không sao",
        # vật nuôi
        "Con mèo leo lên cây không xuống được",
        "Con chó nhà em mắc trên mái nhà, người đi hết rồi",
        # hỏi thăm, cứu cái ghe
        "sạt lở chặn đường, có ai ở trong xóm biết đường khác không",
        "ghe tui chim o ben, nho nguoi cuu ghe len",
    ],
)
def test_everyday_words_are_not_people_trapped(text):
    assert MAC_KET not in analyse(text).hazards


@pytest.mark.parametrize(
    "text",
    [
        "Em bị cuốn xuống cống, nước mạnh quá",
        "em gai bi cuon o cau tran",
        "Chồng em bị trôi mất rồi, ngay ngầm tràn",
        "Xe khách bị lũ cuốn, trời tối quá không thấy ai",
        "Trời ơi con tôi bị nước cuốn",
        "Không thấy ba em đâu, nước chảy xiết",
        "Chưa thấy chồng em về, đi qua ngầm từ trưa",
        "Tìm không ra ba em, nước mạnh lắm",
        "Cháu tôi đi xuồng qua sông từ sáng chưa về",
        "Chồng em chèo xuống ra đồng nước chưa về",  # gõ nhầm dấu "xuồng"
        "Nước cao hơn đầu người rồi",
        "ngap qua dau nguoi roi, ca nha chua ra duoc",
        "Nước lên hoài, hết đường chạy rồi",
        "Nước vô nhà cao lắm, không còn chỗ nào để tránh",
        "Đang bám cột điện giữa nước, cứu với",
        "Đang đứng bám trụ điện, nước xiết",
        "Không bám được cột điện nữa, nước mạnh lắm",
        "Phá mái tôn chui ra ngoài, giờ ngồi trên nóc",
        "Con chó với ông nội kẹt trên mái",
        "Nước đang lên, chờ mãi, nước tới mái rồi",
        "Nhà sập, có ai còn ở trong đó không biết",
        "Nhà đổ, vợ con em còn ở trong",
        "Leo lên được mái nhà rồi mà nước sắp tới",
        "leo len duoc mai bep roi",
        "Nhà bị đất vùi, còn nghe tiếng gọi",
        "3 người bị bùn lấp rồi",
        "Sạt lở đè sập bếp, chồng em mắc trong đó",
        "Nước xiết quá, bám dây mà sắp tuột tay",
        "nuoc chay manh, dang bam vao day, sap tuot tay",
        "Nước dâng tới mai rồi, cứu nhà em với",
        "Đất trượt đè lên nhà, nghe tiếng kêu bên dưới",
        "con toi truot chan bi nuoc cuon",
        "Bác Sáu bị nước kéo xuống mương",
        "Bám được vào trụ điện, tay mỏi lắm rồi",
        "Không có chỗ nào cao để leo, nước lên hoài",
        "Không thấy chị đâu, nước cuốn mạnh lắm",
    ],
)
def test_the_same_words_with_people_in_the_water_still_count(text):
    assert MAC_KET in analyse(text).hazards


@pytest.mark.parametrize(
    "text",
    [
        "Cười xỉu với cái này",
        "mệt xỉu, dọn bùn cả ngày",
        "Đồ ăn ngon xỉu",
        "Buồn ngủ muốn xỉu luôn",
        "Dễ thương quá em xỉu",
        "Nước ngập chút xíu, ăn nhằm gì",
        "Gửi đơn lên xã mà không thấy phản ứng gì",
        "App lỗi, bấm không có phản ứng",
        "Thằng này hết thuốc chữa rồi",
        "chay mau di ba con, sap het gio nhan qua",
        "Áo mới giặt bị ra màu",
    ],
)
def test_figures_of_speech_are_not_a_medical_emergency(text):
    assert CAP_CUU not in analyse(text).hazards


@pytest.mark.parametrize(
    "text",
    [
        # xe cấp cứu chưa tới không phải là "không cần cấp cứu"
        "Mẹ em đau quá mà chưa thấy cấp cứu tới",
        "không cấp cứu kịp là ba em chết",
        "ong noi met lam, chua thay cap cuu",
        "chưa có cấp cứu nào tới, ba em đau lắm",
        # "máu" gõ thiếu dấu trong tin có dấu
        "Mẹ em bị té chảy mau nhiều lắm, nhà đang ngập",
        "Ba em bị tôn cắt, mau chảy không cầm",
        "Chảy máu đi không nổi",
        "chay mau di khong noi",
        "Bà ngoại xỉu, mặt tái mét",
        "Ba tôi bị xỉu giữa nhà",
        "Ảnh té xỉu rồi",
        "Vợ em xỉu tại chỗ",
        "Mẹ em mệt quá sắp xỉu rồi",
        "Ông nội nằm im, lay không phản ứng",
        "goi me khong thay phan ung",
        "Em bé ăn nhầm thuốc chuột",
        "Hết thuốc chữa bệnh tim cho mẹ rồi",
        "het thuoc chua mua duoc, ba em benh tim",
        "Có 1 người vừa vớt lên, không thở",
        "vot len duoc roi ma khong tho",
    ],
)
def test_the_same_words_about_a_sick_person_still_count(text):
    assert CAP_CUU in analyse(text).hazards


def test_food_for_a_week_is_not_an_infant():
    for text in ("Đường ngập, nhà còn được 1 tuần gạo", "duong ngap, con duoc 2 tuan gao"):
        assert Vulnerable.TRE_SO_SINH not in analyse(text).vulnerable, text
    for text in ("Con được 3 tháng, nước vô nhà", "con em duoc 2 tuan, nuoc vo nha"):
        assert Vulnerable.TRE_SO_SINH in analyse(text).vulnerable, text


def test_person_already_found_alive_is_not_ranked_as_still_in_the_water(center):
    from cuunan.domain.enums import Channel

    def level(text: str) -> str:
        return center.ingest(f"{text}, xã Hòa Thịnh", Channel.WEB).priority

    assert level("Ông Năm bị cuốn trôi hôm qua đã tìm thấy, còn sống, đang ở trạm xá") != "P1"
    assert level("Đã tìm thấy ông Bảy còn sống nhưng ông còn kẹt trên mái, nước lên") == "P1"


# ---- nguy hiểm tính mạng nói theo cách khác mà bộ quy tắc xếp P3 (bộ câu mù của người rà)


@pytest.mark.parametrize(
    "text",
    [
        "Có người trôi xuống suối rồi",
        "nguoi troi theo dong nuoc, ai ra cuu voi",
        "anh ba toi bi nuoc keo di",
        "Con tôi bị nước hút xuống cống",
        "dang bam coc dien giua nuoc",
        "Đang bám ngọn cây dừa giữa dòng nước",
        "ko con cho dung nua, nuoc len hoai",
        "nuoc toi mieng roi",
        "Nước tới miệng rồi, tay ôm con",
        "Nác lên tận tra rồi",
        "Tụi con đứng trên gác mà nước tới đầu gối rồi",
    ],
)
def test_other_ways_to_say_there_is_no_way_out_of_the_water(text):
    f = analyse(text)
    assert {Hazard.NUOC_DANG, MAC_KET} <= set(f.hazards), f.hazards


@pytest.mark.parametrize(
    "text",
    [
        "Đồ của người ta trôi theo dòng nước",
        "Nước tới miệng cống rồi",
        "Đang ở trên gác, nước tới đầu gối ở nhà dưới",
        "Hai nhà đủ cọc xe, mai lấy",
        "Đường tối quá không còn chỗ đứng coi hội",
    ],
)
def test_words_close_to_those_are_not_people_in_the_water(text):
    assert MAC_KET not in analyse(text).hazards


@pytest.mark.parametrize(
    "text",
    [
        "Đất trên đồi ụp xuống nhà ông Sáu rồi, còn người ở trong",
        "ng nha toi bi vui trong dat, dao khong kip",
        "cay do de ngang nguoi ba hai, van con tho",
        "nha dang nghieng sap do, ca nha chua chay ra duoc",
        "Nhà lung lay sắp trôi, trong nhà có 5 người",
        "Nhà nghiêng hẳn, lung lay sắp sập, 4 mẹ con ở trong",
    ],
)
def test_other_ways_to_say_people_are_under_or_inside_a_falling_house(text):
    f = analyse(text)
    assert SAT_LO in f.hazards
    assert MAC_KET in f.hazards or f.people_count


@pytest.mark.parametrize(
    "text",
    [
        "Đồ để người ta tới lấy",
        "Hoa màu bị vùi dập hết",
        "Cột đèn nghiêng sắp đổ, xã cho người ra chống",
        "Xe chưa chạy ra được, đường ngập",
    ],
)
def test_words_close_to_a_falling_house_are_not_people_under_it(text):
    f = analyse(text)
    assert not (SAT_LO in f.hazards and MAC_KET in f.hazards)


# ---- độ sâu theo thân người gõ không dấu: "co" cũng là "có", "dau" cũng là "đâu", "cam" cũng là "cám"


@pytest.mark.parametrize(
    "text",
    [
        "nuoc toi co roi",
        "nuoc len toi co, nha 3 nguoi",
        "nc toi co r",
        "nuoc ngang co roi ma chua ai toi",
        "ngap toi co roi",
        "nuoc toi co luon, cuu voi",
        "nước toi co roi",
        "nuoc qua dau roi",
        "nuoc ngap qua dau",
        "nuoc toi dau nguoi lon roi",
        "nuoc toi dau roi cuu voi",
        "nuoc toi dau roi, 2 me con",
        "nuoc toi cam roi",
        "nuoc len toi vai, con em nho",
        "nuoc toi nguc roi",
        "nuoc toi that lung, ba ngoai 80 tuoi",
    ],
)
def test_body_height_without_accents_is_life_danger(text):
    f = analyse(text)
    assert {Hazard.NUOC_DANG, MAC_KET} <= set(f.hazards), f.hazards


@pytest.mark.parametrize(
    "text",
    [
        "nuoc toi co chan thoi",
        "nuoc uong toi co roi, khoi mang",
        "nuoc suoi toi co 5 thung cho ba con",
        "nuoc ngap ngoai duong toi co xe tai cho giup",
        "ngap duong, toi co viec phai di",
        "nuoc toi co ai biet khi nao rut khong",
        "toi co mang nuoc toi cho ba con",
        "nuoc toi dau roi vay moi nguoi",
        "nuoc ngap den dau roi anh",
        "nuoc ngap toi dau duong thoi",
        "nuoc toi dau thon roi",
        "nuoc rut roi toi cam on doi cuu ho",
        "duong ngap toi vai nha dau xom",
        "Nước tôi có rồi, khỏi mang",
        "Nước tới đâu rồi mọi người",
    ],
)
def test_ordinary_words_with_the_same_letters_are_not_deep_water(text):
    assert MAC_KET not in analyse(text).hazards


@pytest.mark.parametrize(
    "text", ["Nước ngang bụng, 3 người lớn", "nuoc toi that lung", "nuoc toi lung quan roi"]
)
def test_waist_deep_water_at_home_is_not_p3(center, text):
    from cuunan.domain.enums import Channel

    assert center.ingest(f"{text}, xã Hòa Thịnh", Channel.WEB).priority != "P3"


@pytest.mark.parametrize(
    "text",
    [
        "cứu bà với",
        "cuu ba voi",
        "giúp bà với",
        "giup ngoai voi con oi",
        "Giúp ông bà với",
        "giúp vợ chồng tui với",
    ],
)
def test_an_old_caller_naming_themselves_is_asking_for_help(text):
    assert analyse(text).asks_for_help


@pytest.mark.parametrize(
    "text", ["Tra cứu bà con với hồ sơ ở đâu", "Cứu trợ bà con với mì tôm", "Đã cứu bà cụ rồi"]
)
def test_other_words_with_cuu_are_not_a_cry_for_help(text):
    assert not analyse(text).asks_for_help


# ---- dấu hiệu sắp sạt lở mà bên dưới còn người ở: ít nhất P2


@pytest.mark.parametrize(
    "text",
    [
        "Vết nứt dài trên đồi sau nhà, nhà em ở ngay dưới chân đồi",
        "Nghe đất kêu ầm ầm trên núi, xóm còn mấy nhà ở dưới",
        "nghe doi sau nha no i am, ca xom so qua",
        "Nước suối tự nhiên đục ngầu, bản mình ở ngay dưới",
        "nuoc do ngau tren nui do xuong, dan ban con o het",
        "Đất đá lăn lộp độp xuống sau nhà, tụi em chưa dám ngủ",
        "Taluy sau nhà phình ra rồi, nhà có hai ông bà",
        "Mặt đất ngoài vườn nứt toác một đường, cả nhà đang ở trong",
        "Sườn đồi rung chuyển, dưới này có 6 hộ dân",
        "Nghe tiếng ầm ầm trên núi, cả bản sợ không dám ngủ",
        "Đồi sau lưng kêu răng rắc rồi bùn chảy xuống vườn, nhà 5 người",
        "Taluy sau nhà vừa sụt một mảng, chưa tới nhà, có bé 5 tuổi",
    ],
)
def test_early_signs_of_a_landslide_above_homes_are_at_least_p2(center, text):
    from cuunan.domain.enums import Channel

    r = center.ingest(f"{text}, xã Hòa Thịnh", Channel.WEB)
    assert r.priority in ("P1", "P2")


@pytest.mark.parametrize(
    "text",
    [
        "Dấu hiệu sắp sạt lở: vết nứt trên đồi, nước suối đục ngầu, người dân cần chú ý",
        "Nếu nghe núi nổ ầm ầm thì bà con chạy ngay",
        "Sấm nổ ầm ầm trên núi, mưa to quá",
        "Nước lũ đục ngầu ngoài đồng, nhà em khô",
        "Cầu bị nứt một đường nhỏ, xe tải đừng đi",
        "Màn hình điện thoại nứt toác rồi, nhà em ở chân đồi",
        "Vết nứt trên đồi đã được lấp, dân về nhà hết rồi",
        "Không thấy vết nứt nào trên đồi sau nhà",
        "Tiếng máy nổ ầm ầm trên đồi, nhà em không ngủ được",
        "Taluy sạt chắn đường vào nhà văn hóa, xe đừng qua",
        "Đồi thông ngoài đèo nứt một đường dài",
    ],
)
def test_words_about_cracks_and_noise_that_are_not_signs_at_a_home(text):
    assert not analyse(text).landslide_signs


@pytest.mark.parametrize(
    "text",
    [
        "Khong lien lac duoc voi ba me o thon Dong tu toi qua, vung do ngap",
        "Gọi cho chị Hai ở xóm dưới hoài không được, nghe nói dưới đó ngập lắm",
        "Con trai chạy xe về quê chưa tới, gọi không nghe máy, đoạn đó đang ngập",
        "Ba em đi thăm lúa chưa về, điện thoại tắt, ngoài đó ngập",
    ],
)
def test_lost_contact_with_someone_in_the_flood_is_at_least_p2(center, text):
    from cuunan.domain.enums import Channel

    assert center.ingest(f"{text}, xã Hòa Thịnh", Channel.WEB).priority in ("P1", "P2")


@pytest.mark.parametrize(
    "text",
    [
        "Gọi thợ sửa máy bơm hoài không được, sân ngập",
        "Gọi tổng đài điện lực không được, đường ngập",
        "Gọi cho em không được thì nhắn tin nha",
        "Xe máy tắt giữa đường ngập",
    ],
)
def test_a_call_nobody_answers_is_not_always_a_missing_person(text):
    assert not analyse(text).contact_lost


@pytest.mark.parametrize(
    "text",
    [
        "cô bị nước cuốn, bám được vào bụi tre",
        "Chú Ba bị lũ cuốn mất tiêu",
        "Dì em bị nước cuốn trôi",
        "cậu Út bị cuốn ngay ngầm tràn",
        "Bầu 8 tháng, bụng đau, nước vô nhà",
    ],
)
def test_uncles_and_aunts_are_people_too(center, text):
    from cuunan.domain.enums import Channel

    assert center.ingest(f"{text}, xã Hòa Thịnh", Channel.WEB).priority == "P1"


@pytest.mark.parametrize(
    "text",
    [
        "Chị Lan bị cuốn vào bộ phim này luôn",
        "Anh Tuấn bị trôi mất chiếc xe, người không sao",
        "Cầu bị nước cuốn, xe đừng qua",
        "Trái trên cây rụng hết, vườn ngập",
    ],
)
def test_names_with_things_carried_off_are_not_people_in_the_water(text):
    assert MAC_KET not in analyse(text).hazards


@pytest.mark.parametrize(
    "text",
    [
        "Cây đổ đè sập nhà, có người bên trong",
        "Đất trên đồi ụp xuống nhà ông Sáu rồi, còn người ở trong",
        "Sạt núi rồi, còn người trong",
        "co 1 nguoi duoi nuoc vua vot len, khong tho",
        "Nước ngập tới cổ má tôi rồi",
        "nuoc toi co roi",
        "Con tôi bị nước cuốn",
        "Nhà nghiêng hẳn, sắp sập, 4 mẹ con ở trong",
    ],
)
def test_an_address_after_the_danger_does_not_hide_it(text):
    """Hầu hết tin kết thúc bằng địa chỉ, mà dạng gấp bỏ dấu phẩy: "bên trong, xã…" từng bị đọc như "người trong xã"."""
    want = set(analyse(text).hazards)
    assert want & {Hazard.MAC_KET, Hazard.CAP_CUU_Y_TE}
    plain = text.isascii()
    assert Hazard.CAP_CUU_Y_TE in analyse("nguoi duoi nuoc vua vot len khong tho xa Hoa Thinh").hazards
    for place in ("xa Hoa Thinh", "thon Phu Huu") if plain else ("xã Hòa Thịnh", "thôn Phú Hữu"):
        assert want <= set(analyse(f"{text}, {place}").hazards), place


def test_people_of_a_village_are_not_people_inside_a_collapsed_house():
    f = analyse("Sập cầu ở đầu thôn, có người trong xóm báo lại")
    assert Hazard.MAC_KET not in f.hazards
