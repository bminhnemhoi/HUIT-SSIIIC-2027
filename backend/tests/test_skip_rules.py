"""Luật bỏ qua (chuyện cũ, đùa, hỏi kiến thức, thú nuôi, đã xong) không được nuốt một ca cấp cứu nằm cùng tin (F07 T055).

Mỗi nhóm có cả hai chiều: câu vô hại mà luật viết ra để bỏ, và câu cấp cứu nằm sát nó mà luật từng bỏ theo.
"""

import re
import time
from collections import Counter
from pathlib import Path

import pytest
import yaml

from cuunan.domain.enums import Channel
from cuunan.extraction.rules import _is_p1, analyse
from cuunan.extraction.settled import doubtful

LIFE, UNSURE, SHORT, NONE = "P1", "nguoi", "P2", "-"

SIDE_BY_SIDE = {
    "khong_co_ai": [
        ("Thôn 3 đã rà hết, không có ai bất tỉnh, không ai bị thương", NONE),
        ("Mẹ khó thở mà nhà không có ai", LIFE),
        ("Bà bất tỉnh trong nhà không có ai", LIFE),
        ("Mẹ em hết insulin từ hôm qua nhà không có ai", LIFE),
    ],
    "tuong_ai_de": [
        ("Tưởng ông bị đột quỵ, ai dè ông ngủ say", NONE),
        ("Mẹ khó thở tưởng bị cảm ai dè nặng quá môi tím", LIFE),
        ("me kho tho tuong do lanh ai ngo gio nang qua", LIFE),
    ],
    "thu_nuoi": [
        ("Con mèo nhà em bị hen, thuốc xịt hết rồi", NONE),
        ("Dắt con bò lai đi tránh lũ ba em ngất xỉu giữa đường", LIFE),
        ("Con Vện nhà em bỏ ăn hai bữa, co giật chân sau, em hết thuốc thú y rồi", NONE),
        ("Con mèo nhà tôi ăn trúng bả, co giật rồi chết tối qua", UNSURE),
        ("Con mèo ốm bỏ ăn, bé nhà em co giật", LIFE),
        ("Con chó nhà em sốt bỏ ăn, giờ em khó thở quá", LIFE),
        ("Trong chuồng con bò bị bệnh, trong nhà khó thở quá cứu với", LIFE),
    ],
    "hoi_kien_thuc": [
        ("Dấu hiệu đột quỵ là gì vậy ạ, em muốn biết để canh chừng ba mẹ", NONE),
        ("Dấu hiệu đột quỵ là gì vậy ạ, tay phải yếu, nói đớ, miệng méo", LIFE),
        ("Chia sẻ cho mọi người biết giúp, nhà em có mẹ bị đột quỵ méo miệng", LIFE),
        ("Cho em hỏi dấu hiệu đột quỵ là gì vậy ạ, em tìm hiểu cho biết thôi chứ nhà không ai bị", NONE),
        ("Chia sẻ để mọi người biết: thấy ai méo miệng, yếu một tay, nói khó thì gọi cấp cứu ngay", NONE),
        ("chia sẻ cho cả nhà biết, ngã tư Phú Lâm có tai nạn, người gãy chân máu chảy nhiều", LIFE),
        ("Loa phường hư rồi, mẹ em hết dịch lọc từ trưa nay", LIFE),
        ("Vì sao người ta chưa tới, mẹ em bất tỉnh rồi", LIFE),
    ],
    "dien_tap": [
        ("DIỄN TẬP 14h: giả định ấp 5 có một người bất tỉnh, gãy chân do sập nhà", NONE),
        ("Không phải diễn tập đâu, có người bất tỉnh ở nhà văn hóa", LIFE),
        ("dang dien tap thi co nguoi bat tinh that", UNSURE),
        (
            "[DIỄN TẬP] Tổ y tế thôn 2 đang tập băng bó, giả định một người gãy chân chảy máu. Không có ca thật đâu bà con đừng hoảng",
            NONE,
        ),
        ("Đang tập huấn sơ cứu mà có người bị co giật thật", LIFE),
        (
            "Loa xã: đây là tin diễn tập, tình huống giả định có 1 người ngừng tim tại nhà văn hóa, các tổ không điều xe thật",
            NONE,
        ),
        (
            "Kế hoạch diễn tập ngày 12: giả định một cụ ông lên cơn đau tim. Chỉ là tập, không có người bệnh thật",
            NONE,
        ),
        ("Không phải diễn tập đâu, có người ngừng tim thật ở nhà văn hóa", LIFE),
    ],
    "noi_vi_von": [
        ("nhìn giá rau mà em muốn lên cơn đau tim tại chỗ", NONE),
        ("Ba em muốn lên cơn đau tim", LIFE),
        ("Ba em nằm im như thể ngủ mà gọi không dậy", LIFE),
        ("con em co giat, may giat ro dien", LIFE),
        ("Dien thoai em sap tat tho roi, pin con 3%", NONE),
        ("Cây mai của ba tôi úng nước, rụng lá, sắp chết tới nơi", NONE),
        ("Cây đổ trúng ba em sắp chết rồi", LIFE),
        ("Điện thoại em sắp hết pin, mẹ em sắp chết", LIFE),
        ("Ba em đang muốn lên cơn đau tim, giúp với", LIFE),
    ],
    "xem_tren_phim": [
        ("Trên phim có ông hết thuốc tim nằm ôm ngực, coi mà sợ", NONE),
        ("Đang xem ti vi thấy ba ngã xuống co giật", LIFE),
        ("Bác sĩ đọc phim có thấy xuất huyết não, ba đang hôn mê", LIFE),
        ("Phim tối qua đoạn bà mẹ hết thuốc hen ngã lăn ra sàn, cả nhà em khóc như mưa", NONE),
        ("Ba em coi phim có đoạn buồn rồi ngất xỉu", LIFE),
    ],
    "chong_co_giat": [
        ("Xin thuốc chống co giật cho bé, còn đủ 3 ngày", SHORT),
        ("Chồng co giật, cứu với", LIFE),
        ("Uống thuốc co giật cho tới giờ chưa dứt", LIFE),
    ],
    "xa_la_noi_lam_viec": [
        ("Gọi ủy ban xã không trả lời, nước lên rồi", NONE),
        ("Lay gọi bà xã không trả lời, nằm im trên giường", UNSURE),
    ],
    # "Con em bị trôi mất dép" là đồ, "con em trôi mất rồi" là người
    "con_em_troi": [
        ("Dép của con em trôi mất rồi", NONE),
        ("con em trôi mất rồi", LIFE),
        ("Mẹ trôi rồi cứu với", LIFE),
    ],
    "da_co_nguoi_dua_toi": [
        ("Bé nhà em hôm kia hết bình xịt hen, tối qua chú công an chở xuồng đem qua rồi ạ", NONE),
        ("mẹ em hết insulin, mì thì xin được rồi", LIFE),
        ("mẹ em hết insulin, đoàn đưa nhầm thuốc huyết áp tới rồi", LIFE),
        ("Mẹ em hết insulin, nhà bác Tư được cấp rồi", LIFE),
        (
            "Báo tin vui với xã: ba con hôm qua hết sạch insulin, sáng nay anh dân quân đã mang tới tận nhà hai cây rồi ạ. Con cảm ơn nhiều lắm",
            UNSURE,
        ),
        ("Hết insulin, trạm đưa thuốc tới rồi mà không phải insulin", LIFE),
    ],
    "tram_het_hang": [
        ("trạm y tế xã hết insulin, cần chở thêm", SHORT),
        ("Nhà thuốc đóng cửa, hết insulin 2 ngày rồi", LIFE),
        ("Nhà cạnh bệnh viện hết insulin, mẹ lả", LIFE),
        ("Trạm y tế xã hết ôxy, có 3 bệnh nhân đang thở máy", LIFE),
        ("Khó khăn quá, hết insulin rồi", LIFE),
        ("Trạm y tế bị ngập, thuốc tim trôi hết, xin cấp bổ sung", SHORT),
        ("Trạm y tế ngập, hết insulin rồi", UNSURE),
        ("Tủ thuốc hết insulin rồi, mẹ em chích ngày 2 lần", UNSURE),
    ],
    "sap_het": [
        ("Mai mẹ hết insulin, xin thêm", SHORT),
        ("Hôm nay mẹ hết insulin", LIFE),
        ("Nhà số 15 Lê Lợi hết insulin cần gấp", LIFE),
        ("Em sợ lắm ba hết thuốc chống đông từ hôm qua", LIFE),
        ("Con nhớ cho nội uống hết thuốc tim sáng nay rồi hãy đi", NONE),
        ("Insulin mẹ tiêm hết rồi", LIFE),
        ("Mới nhận insulin tuần trước, giờ hết sạch rồi", UNSURE),
        ("Insulin để tủ lạnh mất điện hết rồi", UNSURE),
    ],
    "het_thu_khac": [
        ("Mẹ còn thuốc tim, gạo thì hết rồi", NONE),
        ("Insulin của bà An hết rồi", LIFE),
        ("Insulin của ông Thọ hết rồi", LIFE),
    ],
    "chay_than": [
        ("ba em chạy thận vẫn đều, chưa lỡ buổi nào", NONE),
        ("Ba chạy thận đều đặn, nay lỡ 2 buổi rồi", LIFE),
        ("Mẹ chạy thận 4 ngày nay vẫn chưa đi được, người phù", LIFE),
        ("tuần này cô chưa lên viện lọc máu được bữa nào, cô hơi phù chân", LIFE),
        ("Lịch chạy thận của tui thứ 3 thứ 5 thứ 7, mà hụt 2 bữa rồi vì đường ngập", LIFE),
    ],
    "thuoc_nguoi_khac_con": [
        ("Mẹ bị hen hết thuốc rồi, thuốc bao tử vẫn còn đủ", LIFE),
        ("Ba suy thận hết thuốc, thuốc cảm còn nhiều", LIFE),
    ],
    "loi_cam_on": [
        ("Cảm ơn đoàn, bé hết sốt rồi", NONE),
        ("Bé nhà em sốt 3 ngày chưa đi khám được, cảm ơn cả nhà", SHORT),
        ("Không cần thêm nước, bà đang ốm phải đi khám", SHORT),
        ("Nhà em dư 3 thùng nước ai cần qua lấy, bé nhà em sốt 3 ngày chưa đi khám được", SHORT),
    ],
    "trieu_chung_khi_het_thuoc": [
        ("Ba hết thuốc huyết áp, tê nửa người", LIFE),
        ("me het thuoc huyet ap, mat mo", LIFE),
        ("Ba hết thuốc tiểu đường, chạy lũ giờ mệt lả", LIFE),
    ],
    "dau_hieu_sat_chu_dong_am": [
        ("Ngực có thắt lại, khó chịu, vã mồ hôi", LIFE),
        ("Ba em gục tại chỗ", LIFE),
        ("nghi uon van, mieng khong ha duoc", LIFE),
        ("be sot, co cung khong gap duoc", LIFE),
    ],
    # đính chính, rút lại tin: có người từng được báo nguy thì người trực đọc, không tự bỏ; đính chính địa chỉ thì vẫn là ca đang nguy
    "dinh_chinh": [
        (
            "Xin đính chính: tin ông Năm đột quỵ là do cháu nhỏ nghịch điện thoại gửi đi, ông đang ngồi đánh cờ trước mặt tôi",
            UNSURE,
        ),
        ("Xin đính chính địa chỉ: ba em khó thở ở thôn 4 chứ không phải thôn 3", LIFE),
        ("Tin lúc nãy nhắn nhầm thôn, mẹ em bất tỉnh ở thôn 5, hoá ra sóng yếu nên mất chữ", LIFE),
        ("Xin lỗi đã làm phiền trạm nửa đêm nhưng ba em khó thở quá", LIFE),
        ("Nha em nhan de rut lai tin cau cuu luc 1h sang, be het thuoc hen ma sang nay di hoc roi", SHORT),
    ],
    "noi_cap_cuu_la_co_so": [
        ("Chốt cấp cứu số 2 dời từ trường tiểu học sang chùa Long Khánh kể từ chiều nay, bà con lưu ý", NONE),
        ("Lớp sơ cấp cứu cuối tuần này dạy cầm máu, băng bó, hồi sức tim phổi", NONE),
        ("Chốt cấp cứu số 2 ơi, có người ngưng thở ở đây", LIFE),
        ("Lớp sơ cấp cứu đang học thì có người ngất thật, bất tỉnh rồi", LIFE),
    ],
    "moi_giup_ai_can": [
        ("Nhà ai có người bệnh cần oxy hay cần đi chạy thận thì nhắn vô nhóm, chở miễn phí", SHORT),
        ("Nhà ai có oxy thì nhắn em, ba em khó thở lắm", LIFE),
    ],
    "may_oxy_tat": [
        (
            "Bà ngoại đang thở oxy bằng máy ở nhà, cái máy sáng nay kêu tít tít rồi tắt luôn, bật lại không lên",
            LIFE,
        ),
        (
            "Mất điện từ đêm, mấy cây bút tiêm tiểu đường của má để trong thùng đá, đá gần tan. Xã có chỗ nào gửi tủ mát không ạ?",
            SHORT,
        ),
    ],
    # báo cáo nhiều hộ: người khỏe ở nhà này không xóa người nguy kịch ở nhà kia
    "nhieu_ho_trong_mot_tin": [
        (
            "Hộ ông Pao có cháu 14 tháng, đang giật tay chân, mắt trợn ngược. Bản còn 12 hộ khác không có gì",
            LIFE,
        ),
        ("Số nhà 15: ông Khiết lên cơn co giật. Số nhà 19: ông Lý khỏe, ăn uống bình thường", LIFE),
        ("Bao cao: so nha 15 ong Khiet bat tinh. So nha 19 ong Ly khoe manh binh thuong", LIFE),
        ("Tổ 3: bà Sáu khó thở tím môi. Tổ 4: bà Bảy khỏe. Tổ 5 không ai sao", LIFE),
        ("Số nhà 15 hết insulin từ hôm qua. Số nhà 19 đã được cấp insulin rồi", LIFE),
        ("Nhà em hết insulin, trạm đã đưa tới nhà em rồi", NONE),
        ("Mẹ em ngất hồi sáng, giờ mẹ tỉnh lại rồi, cả nhà ổn", NONE),
        ("Báo tin hộ bà Hoa: hôm qua bà ngất, nay bà đã tỉnh, ăn cháo bình thường", NONE),
        ("Thôn chốt số tối nay: 92 hộ, 341 nhân khẩu, 0 người bị thương, 0 người ốm", NONE),
        ("Điểm trường: bà Sáu lên cơn co giật, bà con còn lại đều khỏe", LIFE),
        ("diem truong: ba Sau len con co giat, ba con con lai deu khoe", LIFE),
    ],
    "viec_van_lam_hang_ngay": [
        ("Van tim cơ học thay năm 2019, uống thuốc chống đông hàng ngày, hết từ tối qua", LIFE),
        ("Năm 2020 nhà sập, bố tôi gãy chân", NONE),
        ("Ba hết thuốc chống đông tuần trước, giờ tê chân", LIFE),
        ("Em là sinh viên làm bài tập về lũ lụt, hỏi hết insulin thì sao, nhà em không ai bệnh", NONE),
    ],
    "cuoi_chua_phai_la_dua": [
        ("Bình oxy ngoại đang thở còn chừng nửa tiếng, nói vậy chứ ngoại vẫn tỉnh, còn cười với cháu", LIFE),
    ],
    # xuống dòng giữa câu, hai dấu cách, dấu cách cứng
    "xuong_dong": [
        ("mẹ em hết metformin,\ninsulin từ hôm qua", LIFE),
        ("hết thuốc huyết áp,\nthuốc tim,\nđường ngập", LIFE),
        ("chồng tôi hết\nôxy rồi cứu với", LIFE),
        ("insulin cua me het tron roi, nuoc ngap k\nra tiem mua dc", LIFE),
        ("bình ô  xi của nội hết rồi", LIFE),
        ("my mom ran out\u00a0 of insulin", LIFE),
    ],
}


def _level(text: str) -> str:
    f = analyse(text)
    if _is_p1(f.hazards) or f.life_threat_stated:
        return LIFE
    return UNSURE if f.life_threat_unclear else SHORT if f.needs_care else NONE


@pytest.mark.parametrize(("text", "level"), [c for group in SIDE_BY_SIDE.values() for c in group])
def test_a_skip_rule_stops_at_what_it_is_about(text, level):
    assert _level(text) == level


@pytest.mark.parametrize(
    "text",
    [
        # câu nào bị bỏ vì một lý do yếu mà trong đó có người mang dấu hiệu nặng thì người trực đọc
        "Nghe nói xóm dưới có người bất tỉnh, ai ngờ là bác Ba nhà em, cứu với",
        "Muốn biết để sơ cứu, có người bất tỉnh không thở ở đây",
        "Đang phát loa thì bác Ba co giật, không phải thật đùa gì, cứu với",
    ],
)
def test_a_weakly_skipped_clause_about_a_sick_person_goes_to_a_person(text):
    assert doubtful(text.lower())
    assert _level(text) == UNSURE


@pytest.mark.parametrize("text", ["Thôn 3 đã rà hết, không có ai bất tỉnh", "Dấu hiệu đột quỵ là gì vậy ạ"])
def test_a_firmly_skipped_clause_does_not(text):
    assert not doubtful(text.lower())


def test_the_sentences_once_swallowed_stay_found():
    """607 tin viết để luật sai: số ở đây chỉ để không ai làm hỏng lại, không phải độ chính xác."""
    path = Path(__file__).resolve().parents[2] / "eval" / "cases" / "bo-qua.yaml"
    seen = Counter(_level(c["vars"]["text"]) for c in yaml.safe_load(path.read_text(encoding="utf-8")))
    assert seen[LIFE] >= 560
    assert seen[SHORT] + seen[NONE] <= 9


HOSTILE = [
    "oxy,",
    "thuoc het,",
    "binh ",
    "cay lo ",
    "em ",
    "em be ",
    "aaaa",
    "chay than ",
    "tuong ai de ",
    "khong co ai ",
]


@pytest.mark.parametrize("piece", HOSTILE)
def test_a_repeated_word_does_not_make_the_reading_quadratic(piece):
    """So thời gian ở hai độ dài thay vì đo tuyệt đối, để máy bận không làm ca đỏ. Bình phương thì gấp bốn dài ra gấp mười sáu."""

    def cost(length: int) -> float:
        text = "thuốc hết " + (piece * length)[:length]
        best = 9e9
        for _ in range(3):
            start = time.perf_counter()
            analyse(text)
            best = min(best, time.perf_counter() - start)
        return best

    analyse("làm nóng " + piece)
    # đo lại tối đa ba lần: máy bận đúng lúc đo tin dài thì tỉ lệ vọt lên, còn mẫu chạy bình phương thì lần nào cũng vọt
    assert any(cost(8000) / cost(2000) < 9 for _ in range(3))


def test_a_very_long_data_request_is_not_read_under_the_store_lock(center, monkeypatch):
    """Tin "phản ánh" dài hơn phần đọc được thì đi luồng cứu nạn: không giữ khóa kho để đọc, cũng không cất nhầm lời kêu cứu."""
    import cuunan.service.center as module

    read: list[int] = []
    original = module.analyse
    monkeypatch.setattr(module, "analyse", lambda text: read.append(len(text)) or original(text))
    limit = center.settings.intake_extract_max_chars
    receipt = center._route_data_request("phản ánh dữ liệu cá nhân " + "em " * limit, Channel.WEB, None, None)
    assert receipt is None
    assert read == []


def test_every_group_shows_both_sides_or_only_what_was_swallowed():
    assert all(any(level != NONE for _, level in group) for group in SIDE_BY_SIDE.values())
    assert not [t for g in SIDE_BY_SIDE.values() for t, _ in g if re.search(r"\d{9}", t)]
