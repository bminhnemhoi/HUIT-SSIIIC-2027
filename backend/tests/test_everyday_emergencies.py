"""F07 T052: ca cấp cứu và ca giữa dòng nước kể bằng lời thường ngày phải ra P1; tin dễ nhầm mà vô hại thì không.

Trước 25/12/2026 phần lớn các câu trong ``URGENT`` ra P3: bộ từ vựng chỉ có "bất tỉnh", "khó thở", "cấp cứu"..."""

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.emergency_reading import CASES, score  # noqa: E402
from eval.robustness import reader  # noqa: E402

from cuunan.extraction import in_danger, medical, settled  # noqa: E402
from cuunan.extraction.in_danger import Danger, read_danger  # noqa: E402
from cuunan.extraction.medical import Medical, read_medical  # noqa: E402
from cuunan.extraction.rules import analyse  # noqa: E402
from cuunan.nlp.normalize import normalize_for_match  # noqa: E402
from tests.regex_strings import strings_matching  # noqa: E402

URGENT = [
    "bố tôi bị đột quỵ",
    "Bà tôi bị tai biến, xin giúp với",
    "mẹ em tự nhiên méo mặt, nói ngọng, yếu nửa người",
    "ông nội bị liệt nửa người từ tối qua tới giờ, nhà không ngập",
    "ba em nói đớ, tay chân bên phải không nhấc lên được",
    "chú em đau ngực dữ dội, vã mồ hôi",
    "bố em bị nhồi máu cơ tim cần đi viện gấp",
    "má tui lên cơn đau tim",
    "chồng em tức ngực lan ra tay trái, mặt tái mét",
    "con em thở khò khè tím môi",
    "bé nhà em tím tái rồi",
    "em lên cơn hen mà hết thuốc xịt",
    "bà nội thở không được nữa",
    "cháu bị hóc xương, không thở được",
    "bé nuốt phải đồng xu, mắc ở cổ",
    "chồng em bị ong đốt sưng hết mặt, khó thở",
    "em gái bị dị ứng nặng sưng môi, nổi mẩn khắp người",
    "con em bị sốc phản vệ",
    "anh tôi bị rắn cắn vào chân",
    "có người bị rắn lục cắn, chân sưng to",
    "chồng em bị cột đè gãy chân",
    "ông ngoại té cầu thang chảy máu đầu",
    "bác hàng xóm ngã từ mái tôn xuống nằm không dậy được",
    "em bị tôn cứa đứt tay sâu lắm, máu không cầm",
    "anh ấy bị cây đè vào người",
    "có người bị xe tông nằm giữa đường",
    "ba em bị điện giật",
    "nước vô nhà rò điện, chú em bị giật té xuống",
    "bé bị phỏng nước sôi",
    "chị tôi bị bỏng nặng do cháy bếp ga",
    "cả nhà bị ngộ độc khí than máy phát điện",
    "bà em uống nhầm thuốc diệt cỏ",
    "cả nhà chạy máy nổ trong phòng giờ nhức đầu ói mửa, một đứa gọi không dậy",
    "em trai uống thuốc sâu tự tử",
    "vợ tôi sắp sinh, đau bụng từng cơn",
    "vợ em vỡ ối rồi",
    "chị dâu ra máu, đang mang thai 7 tháng",
    "vợ em trở dạ mà đường ngập hết",
    "em bé sắp ra rồi, đầu thò ra rồi",
    "con em sốt co giật",
    "em tôi đang lên cơn động kinh, sùi bọt mép",
    "mẹ tôi ngất xỉu",
    "ông tôi gọi không dậy nữa",
    "bà ngoại lơ mơ, hỏi không trả lời",
    "bố em bất tỉnh",
    "bà em bị tiểu đường tụt đường huyết, run tay vã mồ hôi",
    "ba tôi hết insulin hai ngày nay, giờ nôn ói, lừ đừ",
    "mẹ tôi suy thận trễ chạy thận 2 ngày, giờ phù và khó thở",
    "ông cụ ngâm nước cả đêm giờ lạnh cóng, run không nổi, nói lẫn",
    "bé người lạnh ngắt, tím môi",
    "em đau bụng dữ dội không chịu nổi",
    "ông nội nôn ra máu",
    "bà đi ngoài ra máu nhiều, xanh xao",
    "bé 8 tháng tiêu chảy 2 ngày, mắt trũng, không chịu bú",
    "cháu tôi bị đuối nước vừa vớt lên",
    "có người trôi sông",
    "em gái em cắt tay tự tử",
    "Có người đang bị nước cuốn",
    "Có người đang bị nước cuốn chỗ cầu tràn",
    "có người đang bị nước cuốn trôi",
    "Có người bị cuốn trôi ở ngầm tràn",
    "anh kia đang bị lũ cuốn",
    "một người đàn ông vừa bị nước cuốn ở cầu",
    "con em bị nước cuốn rồi",
    "em trai tôi bị nước lũ cuốn trôi mất rồi",
    "hai mẹ con bị nước cuốn, đang bám cây",
    "có người đang bám cành cây giữa dòng nước",
    "ảnh níu được cành cây giữa dòng, đầu cứ chìm xuống nổi lên",
    "thấy có người vẫy tay kêu cứu giữa sông",
    "có người rớt xuống sông",
    "có người đang chới với dưới nước",
    "bà cụ bị trôi theo dòng nước",
    "có đứa nhỏ đang chìm",
    "co nguoi dang bi nuoc cuon cho cau tran",
    "em toi dang bi nuoc cuon",
    "co nguoi dang chim duoi song",
    "nước cuốn người rồi cứu với",
    "nhà em đang bị nước cuốn, người còn ở trong",
    "cả nhà đang kẹt trên mái",
    "Cả nhà em đang đứng trên nóc nhà",
    "nhà bị sập, có người bên trong",
    "đất lở vùi lấp nhà hàng xóm, có người bên trong",
    "đang bị mắc kẹt trong xe giữa nước lũ",
    "xe khách đang bị nước cuốn, trên xe có người",
    "nước đang lên nhanh quá, có trẻ nhỏ, không ra được",
    "nước ngập tới ngực rồi",
    "nước dâng tới cổ rồi cứu em với",
    "lửa cháy nhà rồi, có người mắc kẹt",
    "nổ bình gas có người bị thương",
    "thằng em buồn chuyện nợ nần uống thuốc cỏ, miệng rộp đang ói",
    "chau no uong nham paraquat",
    "cả nhà đóng kín cửa chạy máy phát trong bếp, giờ vợ với 2 đứa nhỏ nhức đầu ói mửa",
    "ho nha em dot than trong phong kin cua, gio ai cung nhuc dau buon non",
    "Ho Le Van Nghi bi ran luc cat co ho chan, sung len toi goi",
]
HARMLESS = [
    "em mua thuốc cỏ về xịt ruộng mà nước ngập hết rồi",
    "nhà em có máy phát trong nhà kho, ai cần sạc điện thoại thì ghé",
    "tường nhà em bị rạn lúc cắt điện, nhờ xã qua coi",
    "bố tôi bị đột quỵ năm ngoái, giờ đi lại bình thường, xin mì gói",
    "Bà tôi từng bị tai biến, nay khỏe, hỏi khi nào có điện",
    "ông nội di chứng tai biến 3 năm nay, xin tã người lớn",
    "bố em có tiền sử nhồi máu cơ tim, đang khỏe, hỏi điểm sơ tán ở đâu",
    "nhà có người bệnh tim, thuốc còn đủ 2 tuần",
    "bé nhà em hen suyễn, thuốc xịt còn, xin thêm khẩu trang",
    "cháu ho sổ mũi nhẹ, xin hỏi trạm y tế có mở không",
    "con em dị ứng nhẹ nổi mẩn ở tay, xin thuốc bôi",
    "sau lũ nhà em nhiều rắn quá, xin hỏi cách đuổi rắn",
    "khu em sợ rắn cắn, xin phát ủng",
    "chồng em trầy tay nhẹ, xin bông băng",
    "em bị đứt tay nhẹ đã băng rồi, xin nước uống",
    "gãy cây đè hàng rào, không ai bị gì",
    "nhà bị cây đè sập mái bếp, mọi người ở nhà chú rồi an toàn",
    "khi nào cắt điện để khỏi bị giật vậy xã",
    "xin xã cúp điện khu này phòng điện giật",
    "bếp ga hỏng, xin gạo nấu cơm",
    "nhắc bà con đừng chạy máy phát điện trong nhà kẻo ngộ độc",
    "xin tư vấn ăn gì để tránh ngộ độc sau lũ",
    "vợ em bầu 5 tháng khỏe, hỏi lịch khám thai",
    "vợ em mới sinh tuần trước, mẹ con khỏe, xin bỉm",
    "cháu có tiền sử động kinh, thuốc còn đủ, xin sữa",
    "ông tôi ngủ rồi, mai gọi lại nhé",
    "bà em tiểu đường, thuốc còn, xin đồ ăn ít đường",
    "mẹ tôi suy thận, lịch chạy thận thứ sáu tuần sau, hỏi đường có đi được không",
    "trời lạnh quá, xin chăn mền",
    "em bị đau bụng nhẹ, hỏi trạm y tế mở cửa mấy giờ",
    "bé đi tướt nhẹ, bú bình thường, xin tã",
    "xin áo phao cho học sinh phòng đuối nước",
    "nhà em không ngập, xin hỏi khi nào học sinh đi học lại",
    "nhà tôi không ngập, có mẹ già nằm liệt, xin bỉm người lớn",
    "khu em chưa ngập, xin hỏi lịch xả đập",
    "xóm em không bị ngập, muốn góp 20 thùng mì",
    "đường ngập nhưng nhà không ngập, nhà có cụ 90 tuổi, mọi người ổn, xin nước uống",
    "xe máy đang bị nước cuốn, người đã lên bờ an toàn",
    "đàn vịt đang bị nước cuốn",
    "có người đang vớt củi bị nước cuốn trôi về",
    "cái ghe đang bị nước cuốn, không có ai trên ghe",
    "hoa màu của bà con đang bị nước cuốn",
    "nhà em có người đang bị nước cuốn mất xe, người không sao",
    "nước cuốn trôi cầu tạm, không ai bị gì",
    "đường đang bị ngập, có người nào biết đường khác không",
    "có người đang bị cuốn vào trò chơi điện tử haha",
    "đang có người đi phát mì tôm",
]
# "nằm ngoài", "ông trước nhà" từng bị đọc thành "năm ngoái", "trước": cả câu cấp cứu bị coi là chuyện cũ
LYING_OUTSIDE_IS_NOT_LAST_YEAR = [
    "Ông cụ nằm ngoài sân bất tỉnh",
    "Ông cụ nằm ngoài bất tỉnh",
    "Mẹ em nằm trước hiên gãy chân",
    "ong cu nam ngoai san bat tinh roi",
    "chi Lan truoc nha bi dien giat",
    "Thằng trước nhà bị nước cuốn rồi",
    "Nước cao hơn năm 2020 rồi, cả nhà trên mái",
]
LONG_AGO = [
    "Năm ngoái ông cụ bất tỉnh ngoài sân, giờ khỏe rồi",
    "Hồi năm ngoái nước lên tới mái, giờ khô ráo",
    "Đợt trước có người chết đuối ở đây",
    "Lụt năm Thìn nước ngập nóc nhà, chết mấy người",
]


@pytest.fixture(scope="module")
def level(tmp_path_factory):
    return reader(tmp_path_factory.mktemp("doc"))


@pytest.mark.parametrize("text", URGENT)
def test_an_emergency_in_everyday_words_is_p1(level, text):
    assert level(text) == "P1", analyse(text).hits


@pytest.mark.parametrize("text", HARMLESS)
def test_a_harmless_lookalike_is_not_p1(level, text):
    assert level(text) != "P1", analyse(text).hits


@pytest.mark.parametrize("text", LYING_OUTSIDE_IS_NOT_LAST_YEAR)
def test_where_somebody_lies_is_not_read_as_a_past_year(level, text):
    assert level(text) == "P1", analyse(text).hits


@pytest.mark.parametrize("text", LONG_AGO)
def test_a_story_of_a_past_year_is_not_p1(level, text):
    assert level(text) != "P1", analyse(text).hits


def test_development_set_keeps_its_level():
    """Tập phát triển: không ca cấp cứu nào xuống P2 hay P3, không tin vô hại nào lên P1, hàng chờ không phình ra."""
    table, wrong = score(CASES)
    assert wrong == []
    assert sum(table["P1"].values()) == 250
    assert table["P1"]["CHO_NGUOI_DUYET"] <= 2
    assert table["KHONG_P1"]["CHO_NGUOI_DUYET"] <= 20


def test_a_recovered_person_does_not_hide_the_next_one(level):
    assert level("Mẹ em ngất lúc sáng, giờ tỉnh rồi, đang ăn cháo") != "P1"
    assert level("Mẹ em ngất lúc sáng, giờ tỉnh rồi, nhưng bố em vừa ngã cầu thang chảy máu đầu") == "P1"


def test_one_unclear_sign_goes_to_a_person_two_make_an_emergency():
    assert read_medical("bác hàng xóm nói lẫn") == Medical.CHUA_RO
    assert read_medical("bác hàng xóm nói lẫn, mặt tái mét") == Medical.CO
    assert read_medical("xin mì gói với nước uống") == Medical.KHONG


def test_a_bite_without_other_signs_goes_to_a_person(level):
    assert level("thằng nhỏ bị chó dại cắn") == "CHO_NGUOI_DUYET"


def test_someone_still_inside_a_burning_house_outranks_those_already_out(level):
    text = "Khu chợ cháy ba ki ốt, đã đưa ra 7 người, còn mẹ già trên gác xép"
    assert Danger.CHAY_CO_NGUOI in read_danger(text.lower(), lambda t: t)
    assert level(text) == "P1"


# Mẫu nào cũng phải tự lọt qua bộ lọc sơ bộ đứng trước nó: bộ lọc chỉ để nhanh, không được giấu một câu nào.
BEHIND_A_PREFILTER = [
    *((in_danger, name, "_WORTH_READING") for name in (
        "_IN_TROUBLE", "_HOLDING_ON", "_WRECK", "_FLOOD_TOOK_HOUSES", "_CAR_IN_WATER", "_THROWN", "_CAME_DOWN", "_MAYBE_SOMEONE"
    )),
    *((settled, name, "_MAYBE_SETTLED") for name in (
        "_LONG_AGO", "_LONG_AGO_ACCENTED", "_ZODIAC_YEAR", "_IF_SOMEBODY", "_FINE", "_NOBODY", "_EDUCATION", "_ANIMAL", "_DOG", "_MACHINE", "_RECORD", "_THOUGHT",
        "_SHARING", "_WHAT_SIGN", "_DRILL_WORDS", "_RETRACTS"
    )),
]  # fmt: skip


@pytest.mark.parametrize(
    ("module", "pattern", "prefilter"), BEHIND_A_PREFILTER, ids=[p for _, p, _ in BEHIND_A_PREFILTER]
)
def test_a_prefilter_never_hides_what_the_pattern_behind_it_reads(module, pattern, prefilter):
    said = strings_matching(getattr(module, pattern), 1500)
    assert said
    gate: re.Pattern[str] = getattr(module, prefilter)
    assert [s for s in said if not gate.search(normalize_for_match(s))] == []


def test_each_medical_pattern_is_compiled_on_folded_text():
    """Dấu hiệu nặng và nhẹ dò trên dạng gấp: một chữ có dấu lọt vào mẫu là mẫu không bao giờ khớp."""
    for signs in (medical._SERIOUS, medical._MILD):
        assert [k for k, rx in signs.items() if not rx.pattern.isascii()] == []
