"""Từ câu chữ tới mức: phân biệt P2 với P3 và ca đã xong với ca còn mở theo eval/HUONG-DAN-GAN-NHAN.md (F11, 24/12/2026).

Mỗi tin đi qua bộ quy tắc và bước xếp mức với cùng một vị trí cấp xã, không qua trung tâm. Tin là tin tổng hợp, không chép từ
kịch bản. Bộ 120 tin viết trước khi sửa luật nằm ở eval/cases/phan-biet-muc.yaml, không dùng ở đây.
"""

import dataclasses

import pytest

from cuunan.domain.enums import Channel, Hazard, LocationResolution, Priority, ResultSource, Vulnerable
from cuunan.domain.models import ExtractedRequest, Incident, Location, TriageDecision
from cuunan.extraction.closed import closing_covers
from cuunan.extraction.rules import analyse
from cuunan.triage import triage
from cuunan.triage.scoring import P2_FLOORS
from tests.conftest import T0

LOC = Location(
    lat=12.89,
    lon=109.25,
    commune_code="22276",
    commune_name="Xã Hòa Thịnh",
    resolution=LocationResolution.XA,
    confidence=0.6,
)
P1, P2, P3, HUMAN = Priority.P1, Priority.P2, Priority.P3, Priority.CHO_NGUOI_DUYET


def decide(text: str) -> TriageDecision:
    f = analyse(text)
    fields = {k: v for k, v in dataclasses.asdict(f).items() if k != "hits"}
    # như ExtractionService: nạn nhân còn kẹt thì bỏ cờ "đã an toàn"
    if f.reporter_is_victim and Hazard.MAC_KET in f.hazards:
        fields["says_already_safe"] = False
    req = ExtractedRequest(
        report_id="m1",
        channel=Channel.WEB,
        received_at=T0,
        location=LOC,
        extraction_confidence=0.6,
        source=ResultSource.RULES,
        model_version="t",
        **fields,
    )
    inc = Incident(
        report_ids=["m1"],
        requests=[req],
        location=LOC,
        hazards=req.hazards,
        vulnerable=req.vulnerable,
        water_trend=req.water_trend,
        people_count=req.people_count,
        first_reported_at=T0,
        last_update_at=T0,
        credibility=0.5,
    )
    return triage(inc, T0, abstain_below_confidence=0.5)


# ---- sàn P2: cần thuốc hay y tế


@pytest.mark.parametrize(
    "text",
    [
        "ong toi bi gout, thuoc troi het theo lu roi, xin tram xa cho it",
        "Em chăm má bệnh thận, còn hai gói thuốc thôi, đò chưa chạy",
        "Con gái nóng sốt 38 độ rưỡi, nhà đang ngập, có ai là y tá ghé coi giùm",
        "chau em non oi tu khuya, duong ngap, nho y te xem ho",
        "Vết thương ở chân ba em sưng tấy, nhiễm trùng rồi, đường ngập không ra trạm xá",
        "Anh Hai lên lịch chạy thận ngày mai mà nước ngập kín đường, nhờ ghe đưa giúp",
        "Ông em cần thay băng vết mổ mỗi ngày, y tá không vô được vì ngập",
        "Tôi sống một mình, nhà trôi hết rồi, giờ không muốn sống nữa",
        "Thuốc huyết áp của bà nội chỉ còn một viên, không gấp lắm nhưng nhờ ai mang giúp",
    ],
)
def test_someone_who_needs_medicine_or_care_is_p2_with_the_reason(text):
    d = decide(text)
    assert d.category == P2, d.rationale_vi
    assert "R_CAN_THUOC_Y_TE" in d.rule_hits
    assert "cần thuốc hoặc cần y tế" in d.rationale_vi


@pytest.mark.parametrize(
    "text",
    [
        "Đã ở nhà văn hóa rồi nhưng bà em cần bác sĩ khám giúp, bà ho sốt cả đêm",
        "O em lên trường ở rồi, mà quên thuốc tim ở nhà, ai qua lấy giùm",
    ],
)
def test_already_in_a_safe_place_but_still_needs_care_is_p2(text):
    """Hướng dẫn gán nhãn: đã tới chỗ an toàn nhưng vẫn cần thuốc hoặc y tế thì là P2, không phải P3."""
    assert decide(text).category == P2


@pytest.mark.parametrize(
    "text",
    [
        "Trạm y tế thông báo: đã có thuốc, bà con khỏi lo",
        "Nhà em đủ thuốc men, đồ ăn, không cần gì",
        "Cháu hết sốt rồi, cảm ơn cô y tá",
        "Xe này thuộc xã nào quản lý vậy, em cần hỏi",
        "Sốt ruột quá không biết khi nào nước rút",
        "Hết thuốc lá rồi, ai bán không",
        "Xin tư vấn thuốc diệt muỗi sau lũ",
        "Đề phòng tiêu chảy sau lũ, bà con nhớ uống nước đun sôi",
        "Cả xóm cần nước uống, mì gói, thuốc cảm, nước rút rồi",
        "thuoc tru sau nha em bi uot het roi, nuoc rut roi",
        "Cho xin vài viên thuốc giảm đau, không gấp đâu, đường nhà em đi được rồi",
    ],
)
def test_medicine_and_fever_words_without_a_need_stay_p3(text):
    d = decide(text)
    assert d.category == P3, d.rule_hits


# ---- sàn P2: người khó tự đi cần được đưa đi, chỗ đang ở không còn an toàn


@pytest.mark.parametrize(
    "text",
    [
        "Mẹ em 72 tuổi đi chậm lắm, nước mới tới ngõ, nhờ đội đưa mẹ ra trường trước tối",
        "Vợ em bầu 6 tháng, muốn xin xuồng rước vợ ra phố trước khi nước vô nhà",
        "Bác Năm bị cụt tay sống một mình ven suối, lũ về, ai ghé đón bác giùm",
        "Chỗ em ở không còn an toàn nữa rồi, nước tràn vô sân",
        "Cả nhà cần chỗ an toàn, nước vô nhà rồi",
        "Có 3 đứa nhỏ với một bà bầu, xin dời đi sớm, nước cách nền có một tấc",
    ],
)
def test_people_to_be_moved_before_the_water_comes_are_p2(text):
    d = decide(text)
    assert d.category == P2, d.rationale_vi
    assert "R_CAN_DUA_DI" in d.rule_hits
    assert "đưa đi khi còn kịp" in d.rationale_vi


@pytest.mark.parametrize(
    "text",
    [
        "Em đợi đón con tan học, đường hơi ngập",
        "Đã đưa bà ra trường rồi, bà khỏe, nước chưa vô nhà",
        "Đơn vị nào nhận chở gạo giúp, trường ngập hết",
    ],
)
def test_moving_words_about_other_things_stay_p3(text):
    d = decide(text)
    assert d.category == P3, d.rule_hits


# ---- sàn P2: bị nước, sạt lở cắt đường ra


@pytest.mark.parametrize(
    "text",
    [
        "Nhà em 4 người, nước bao vây hết rồi, chưa ngập trong nhà",
        "Bản em đứt đường từ hôm kia, 40 hộ hết gạo",
        "quanh nha toan nuoc, nha 3 nguoi con do an 1 ngay",
        "Xóm tui không ai dám ra vì nước chảy mạnh quá",
        "Nước đã rút bớt nhưng đường ra còn đứt, nhà em hết đồ ăn",
        "We are 5 people, flood water all around the house, food for one day",
    ],
)
def test_people_whose_way_out_is_cut_are_p2(text):
    d = decide(text)
    assert d.category == P2, d.rationale_vi
    assert "R_BI_CAT_DUONG_RA" in d.rule_hits
    assert "cắt đường ra" in d.rationale_vi


def test_cut_off_ends_when_the_water_falls_and_nobody_lacks_anything():
    d = decide("Nước đang rút, đường ra xóm còn đứt, nhà em ai cũng bình thường")
    assert d.category == P3, d.rule_hits


@pytest.mark.parametrize(
    "text",
    [
        "Đường ra chợ ngập, xe máy không qua được, bà con đi vòng qua cầu mới",
        "Cầu vô xóm bị cuốn, đi đường khác nha bà con",
        "Nước rút rồi, đường ra quốc lộ thông rồi",
    ],
)
def test_road_notices_are_not_people_cut_off(text):
    d = decide(text)
    assert d.category == P3, d.rule_hits


# ---- mất liên lạc và trú trên gác nói theo cách khác


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("Chú tui đi bắt cá từ trưa chưa thấy về, nước lũ lớn lắm", "R_MAT_LIEN_LAC_CHO_NGAP"),
        ("nhan tin cho me hoai khong ai tra loi, xom me dang ngap", "R_MAT_LIEN_LAC_CHO_NGAP"),
        ("Mất sóng với nhà dì Tư từ hôm qua, vùng đó ngập sâu", "R_MAT_LIEN_LAC_CHO_NGAP"),
        ("Nhà em mới cõng ông lên gác xong, ở thôn Phú Lễ", "R_TRU_TREN_GAC"),
        ("The ground floor is flooded, we moved upstairs with grandma", "R_TRU_TREN_GAC"),
    ],
)
def test_lost_contact_and_shelter_upstairs_in_other_words(text, code):
    d = decide(text)
    assert d.category == P2, d.rationale_vi
    assert code in d.rule_hits


@pytest.mark.parametrize(
    "text",
    [
        "Chồng em đi làm chưa về, tối nay nấu cơm trễ",
        "Nhắn hỏi giá gạo mà không ai trả lời",
        "Mấy đứa em ngồi lên gác học bài",
        "Điện cúp tới mai, đường còn ngập",
    ],
)
def test_everyday_waiting_and_upstairs_stay_p3(text):
    d = decide(text)
    assert d.category == P3, d.rule_hits


@pytest.mark.parametrize(
    "text",
    [
        "Nước vào nhà tới đầu gối, 4 người đã lên gác. Chưa cần cứu ngay, nhờ theo dõi giúp.",
        "Nha ngap nua met, ca nha dang o tren lau, chua can giup gap, co gi goi lai",
        "Nước vào nhà rồi, đồ đạc đã đưa lên gác, cả nhà cũng đang ở trên gác, chưa cần cứu",
        "Nước ngập nhà, cả nhà và đồ đạc còn trên gác, chưa cần cứu ngay",
    ],
)
def test_not_asking_for_rescue_yet_does_not_empty_the_upstairs_floor(text):
    """ "Chưa cần cứu" là lời hẹn: người vẫn ở trên gác trong nhà ngập, nên giữ mức P2 và vẫn được xét điều đội."""
    d = decide(text)
    assert d.category == P2, d.rationale_vi
    assert "R_TRU_TREN_GAC" in d.rule_hits


@pytest.mark.parametrize(
    "text",
    [
        "Nước mới tới ngõ, nhà 6 người có gác, gạo đủ hai ngày. Chưa cần cứu, chỉ nhắn để theo dõi.",
        "Lần này nước mới tới sân, nhà tôi 4 người, đồ đạc còn trên gác từ tuần trước, chưa cần giúp chi",
        "Hồi khuya nhà ngập phải lên gác, giờ cả nhà đã qua trường học an toàn rồi, chưa cần giúp gì",
    ],
)
def test_not_asking_for_rescue_yet_stays_p3_when_nobody_is_upstairs(text):
    assert decide(text).category == P3


# ---- ca đã xong, lời nhờ đã rút lại, tin cũ, diễn tập


@pytest.mark.parametrize(
    "text",
    [
        "Ông Sáu 80 tuổi nằm liệt ở Hòa Xuân đã được khiêng xuống ca nô, lên trạm xá rồi. Đội nào đang tới thì quay đầu "
        "nhường nhà khác",
        "Bà ngoại em 90 tuổi, nước vô nhà, dân quân cõng qua nhà văn hóa rồi. Bà ổn, em xin rút lại lời nhờ",
        "Nhà em trên mái tối qua, giờ cả nhà đã lên thuyền vô bờ, không cần ghe nữa, cảm ơn đội",
        "Hồi khuya kẹt trên gác, giờ đã qua trường học an toàn cả rồi, khỏi vô nữa nghe",
        "Xin hủy yêu cầu lúc nãy, nhà em có ghe hàng xóm chở qua ủy ban rồi, 4 người khỏe hết",
        "Không cần ghe nữa, nhà em tự ra được rồi",
        "me em da vao vien roi, me on, khoi can ghe nua nha",
    ],
)
def test_finished_or_withdrawn_requests_are_p3_and_say_so(text):
    d = decide(text)
    assert d.category == P3, d.rationale_vi
    assert "R_BAO_DA_AN_TOAN" in d.rule_hits
    assert "đã xong hoặc rút lại lời nhờ" in d.rationale_vi


@pytest.mark.parametrize(
    "text",
    [
        "Bài cứu 5 người trên mái là chuyện hôm 20, xong lâu rồi",
        "bai 3 nguoi ket tren mai la chuyen tuan truoc, giai quyet xong roi",
        "Video người bị nước cuốn đó là clip cũ năm ngoái, bà con đừng hoang mang",
        "Tin đồn vỡ đập cuốn trôi 3 người là không có thật",
        "Diễn tập: giả định 5 người mắc kẹt trên mái nhà tại thôn 2. Cấp cứu 2 người bị thương.",
        "Tin thử, bỏ qua: nhà có người bị thương",
    ],
)
def test_old_stories_rumours_and_drills_do_not_open_a_p1(text):
    d = decide(text)
    assert d.category == P3, d.rationale_vi
    assert "R_KE_CHUYEN_DA_XONG" in d.rule_hits
    assert "chuyện đã xong, tin cũ, diễn tập" in d.rationale_vi


@pytest.mark.parametrize(
    "text",
    [
        # một người đã an toàn, người khác vẫn đang gặp nạn
        "Ba em vẫn kẹt trên mái, má em đã vào viện rồi",
        "Ba kẹt trên mái nước xiết lắm. Bà đã qua trường học rồi, bà ổn",
        "3 đứa nhỏ kẹt trong nhà nước ngập. Bà đã lên trạm y tế, bà ổn rồi",
        "Ba em kẹt trên mái. Em đã lên bờ, em ổn rồi",
        "Nhà em 3 người trên mái, hàng xóm đã an toàn hết rồi",
        "Mẹ đã vào viện, không cần xe nữa, nhưng ba còn kẹt trong nhà, nước tới ngực",
        "Vợ con em đã lên thuyền, còn em với ông nội trên mái chưa ai đón",
        # mới xong một phần
        "6 người kẹt trên mái, mới đưa 4 người vô bờ rồi, cảm ơn anh em",
        "Đưa 4 người vô viện rồi, 2 người còn kẹt dưới đống đổ nát",
        # nhường, từ chối một thứ nhưng vẫn đang nguy hiểm
        "Nhà em nước ngang ngực, cứ nhường nhà khác trước cũng được",
        "Không cần xe nữa mà cần ghe, 3 người trên mái, nước lên nhanh",
        # chuyện cũ mà chưa xong, hoặc chuyện cũ và chuyện mới trong một câu
        "Bài hôm qua chưa ai cứu, 5 người vẫn còn trên mái",
        "Chuyện hôm qua xong rồi nhưng giờ nhà em lại bị kẹt trên mái",
        "Tin cũ rồi nha, nhà em 5 người ngồi trên mái đây",
        "Bài kia xong rồi, nhà em 5 người trên mái, nước xiết",
        "Hôm 27 bị ngập, tới giờ 2 người vẫn trên mái",
        # không phải diễn tập, không phải tin giả
        "Đang diễn tập thì có người đuối nước thật, cứu với",
        "Đây không phải diễn tập, 4 người mắc kẹt trên mái nhà ở Hòa Thịnh",
        "Tin này không phải tin giả, 3 người kẹt trên nóc nhà thật",
        "Tin đồn vỡ đập là giả, nhưng nhà em 3 người trên mái thật",
        # "anh Huy yêu cầu" không phải hủy yêu cầu
        "anh Huy yêu cầu cứu gấp, 3 người kẹt trên mái",
    ],
)
def test_someone_still_in_danger_stays_p1_next_to_a_finished_story(text):
    d = decide(text)
    assert d.category == P1, d.rationale_vi


@pytest.mark.parametrize(
    "text",
    [
        "Nhà em 5 người trên mái, nước xiết, thôi khỏi vô nữa, cảm ơn các anh",
        "nha 5 nguoi tren mai, 3 nguoi da len thuyen roi, cam on",
        "ba em ket tren mai, ba da vao vien roi, on roi",
        "Bà đã lên trạm y tế, bà ổn rồi, 3 đứa nhỏ kẹt trong nhà nước ngập",
        "Nhà tôi kẹt trên mái nhưng giờ đã an toàn rồi, xã Hòa Thịnh",
    ],
)
def test_when_done_and_danger_cannot_be_told_apart_it_is_never_p3(text):
    assert decide(text).category in (P1, HUMAN)


@pytest.mark.parametrize(
    "text",
    [
        "Đã báo lên ủy ban rồi mà chưa ai tới, nhà em bị nước bao vây hết gạo",
        "Đã nhắn tới trưởng thôn rồi, nhà em bị nước bao vây",
        "Má em đã lên trạm xá rồi, nhà em nước bao vây, hết gạo hai ngày",
    ],
)
def test_a_done_word_does_not_close_what_is_still_needed(text):
    assert decide(text).category == P2


# ---- tin tình hình: điểm tránh trú, thông báo chung, báo đường, tin chép lại


@pytest.mark.parametrize(
    "text",
    [
        "Trường mầm non thôn 4 đang có 32 người tránh lũ, thiếu mì, nước uống và sữa cho 2 bé 6 tháng. Xe tải vô được",
        "Điểm sơ tán nhà văn hóa thôn Mỹ Lệ có 50 người, 6 cụ già, thiếu chăn mền",
        "Tụi em đang trú ở trường cấp 2, 12 người khỏe cả, chỉ thiếu nước uống",
        "Nhà em đang ở nhờ nhà thờ, nghe nói nước còn lên lại, bữa nào về được vậy",
        "Diem tranh lu o hoi truong xa co 40 nguoi, can them com va den pin",
    ],
)
def test_a_shelter_that_lacks_supplies_is_p3(text):
    d = decide(text)
    assert d.category == P3, d.rationale_vi
    assert "R_DIEM_TRANH_TRU" in d.rule_hits or "R_BAO_DA_AN_TOAN" in d.rule_hits


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("Điểm sơ tán trường tiểu học có 30 người, thiếu thuốc huyết áp cho 3 cụ già", "R_CAN_THUOC_Y_TE"),
        (
            "Điểm sơ tán trường tiểu học có 30 người, 1 bé 4 tuổi bị sốt từ khuya, nhờ y tế ghé",
            "R_CAN_THUOC_Y_TE",
        ),
        ("Hội trường xã có 25 người trú, nước cách nền hai tấc, còn lên", "R_CAN_DUA_DI"),
        ("Trường học đang có 60 người tránh lũ, nước lên tới sân, trường có lầu", "R_CAN_DUA_DI"),
    ],
)
def test_a_shelter_with_sick_people_or_water_near_is_p2(text, code):
    d = decide(text)
    assert d.category == P2, d.rationale_vi
    assert code in d.rule_hits


@pytest.mark.parametrize(
    "text",
    [
        "Nuoc vo hoi truong roi, 30 nguoi dang tru trong do, khong co cho cao",
        "Nhà văn hóa bị ngập rồi, 24 người đang chạy lên đồi, có mấy đứa nhỏ",
        "Điểm sơ tán có 40 người, 1 cụ khó thở tím tái",
        "Tụi em 5 người đang trú ở trường, ba em còn kẹt trên mái nhà",
        "Đang ở trường tránh lũ mà ông em nằm liệt còn ở nhà, nước vô nhà rồi",
        "Trường bị sập, 10 học sinh kẹt bên trong",
    ],
)
def test_danger_at_or_outside_a_shelter_is_p1(text):
    d = decide(text)
    assert d.category == P1, d.rationale_vi


@pytest.mark.parametrize(
    "text",
    [
        "Thông báo: nước sông lên nhanh, bà con chú ý ưu tiên đưa người già, trẻ nhỏ đi trước",
        "Ban chỉ huy khuyến cáo bà con vùng trũng chủ động di dời người già, phụ nữ mang thai trước 17 giờ",
        "Bà con chú ý, đường xuống chợ ngập, xe máy đừng qua",
        "Núi lở trên đèo Cả, các xe quay đầu",
        "Đường lên xã đất đá đổ nhiều chỗ, đoàn từ thiện quay xe lại giùm, gửi đồ ở trụ sở rồi có người gùi vô sau",
        "duong ve xa sat lo, xe tai khong qua duoc, doan tu thien doi mai",
        "Nước lên nhanh, nhiều nhà đã vô nước, bà con dọn đồ lên cao. Ai cần di dời người già, trẻ nhỏ thì nhắn vị trí cho nhóm",
    ],
)
def test_general_notices_are_p3_and_say_so(text):
    d = decide(text)
    assert d.category == P3, d.rationale_vi
    assert "R_THONG_BAO_CHUNG" in d.rule_hits
    assert "Thông báo chung" in d.rationale_vi


@pytest.mark.parametrize(
    "text",
    [
        "Bà con chú ý giúp, nhà bác Tư có 2 cụ kẹt trên mái",
        "Cảnh báo: lũ về, cụ 85 tuổi ở xóm dưới một mình, nước lên nhanh",
        "Núi lở trên đèo vùi một xe khách, có người bên trong",
        "Đường sạt lở, đất vùi hai người đi xe máy",
        "Bà con ơi đừng đi đường đó, có người vừa bị nước cuốn",
        "Thông báo khẩn: thôn Đông nước lên nhanh, người già trẻ nhỏ chưa đi được",
        "Mọi người ơi giúp đưa bà cụ bị liệt ở xóm 3 ra với, nước lên nhanh",
        "Ai ở gần chú ý giúp, có bà già ở một mình nước lên nhanh",
    ],
)
def test_a_notice_that_names_someone_in_danger_stays_p1(text):
    d = decide(text)
    assert d.category == P1, d.rationale_vi


@pytest.mark.parametrize(
    ("text", "level"),
    [
        ("Cụ bà 80 tuổi kẹt trên mái, nước xiết. Bài này em thấy trên nhóm xã, ai ở gần giúp", HUMAN),
        ("Khẩn: 4 người trên mái ngói ở Hòa Thịnh (chép lại, không biết ai đăng)", HUMAN),
        ("Nhà em 4 người trên mái ở Hòa Thịnh, nhờ mọi người chia sẻ", P1),
        ("Em thấy trên mái nhà bên kia có 3 người đang kẹt, nước xiết", P1),
    ],
)
def test_a_copied_post_goes_to_a_human_a_witness_does_not(text, level):
    assert decide(text).category == level


def test_vy_da_is_a_place_not_a_finished_story():
    assert not analyse(
        "Từ Vỹ Dạ ra bệnh viện đi đường nào, em phải chở vợ đi mổ bắt con sáng mai"
    ).says_already_safe


# ---- câu vô can ghép vào tin nguy hiểm không được che tin đó (tìm ra 24/12 khi ghép tự động: luật ca đã xong bỏ sót P1)

_IN_DANGER = [
    "Con tôi mất tích từ chiều",
    "Nhà em có 5 người trên mái, nước xiết",
    "Có bé mới sanh 5 ngày, nước tới giường",
    "Bà bị đột quỵ nằm liệt 2 năm, nước vô nhà",
    "Ba em khó thở tím tái",
    "nuoc toi noc roi",
    "co hai me con bi nuoc cuon",
    "di em bi nuoc cuon troi",
    "hang xom da len thuyen roi em voi 2 dua nho tren mai",
    "nuoc me tran roi, ca nha o tren gac",
    "Bà nội nằm liệt, nước vào nhà, nước chưa giảm",
    "Có người nguy hiểm tính mạng",
    "Nước đã vào trường, 20 học sinh còn trong lớp",
    "em be moi sinh, nuoc vao nha",
    "em be moi sinh nuoc vao nha",
    "ong em cut chan khong di duoc nuoc vo nha",
]


@pytest.mark.parametrize(
    "text",
    [
        "con toi tim tai khong tho xa hoa thinh",
        "nuoc ngap qua dau xa hoa thinh",
        "Nước ngập tới cổ thôn Phú Lợi",
    ],
)
def test_a_place_typed_right_after_the_danger_does_not_hide_it(text):
    assert decide(text).category == P1


_BEFORE = [
    "Thông báo: ",
    "Bà con chú ý, ",
    "Cập nhật tình hình: ",
    "Má em đã vào viện rồi, má ổn. ",
    "Hàng xóm đã an toàn rồi. ",
]
_AFTER = [
    ". Bà con chia sẻ giúp",
    ". Điểm sơ tán ở trường thì còn xa lắm",
    ". Má em đã vào viện rồi, má ổn",
    ". Không cần xe, cần ghe",
    ". Đội khác đã lên thuyền rồi",
    ". Bài hôm qua xong rồi",
    ", hàng xóm đã an toàn hết rồi",
    " bai hom qua xong roi",
    " ma em da vao vien roi ma on",
    " hang xom da an toan het roi",
]


@pytest.mark.parametrize("danger", _IN_DANGER)
def test_an_unrelated_sentence_never_hides_a_danger(danger):
    assert decide(danger).category == P1
    for text in [b + danger for b in _BEFORE] + [danger + a for a in _AFTER]:
        assert decide(text).category in (P1, HUMAN), text


@pytest.mark.parametrize(
    "text",
    [
        "Cả nhà 4 người trên gác, nước mé tràn rồi, má em liệt. Má em đã vào viện rồi, má ổn",
        "Ông với mẹ kẹt trong nhà nước ngập, mẹ đã ra được trường rồi, mẹ ổn",
    ],
)
def test_one_person_out_does_not_close_the_whole_house(text):
    assert decide(text).category in (P1, HUMAN)


@pytest.mark.parametrize(
    ("text", "level"),
    [
        # hàng xóm đã đi, người trong tin thì chưa
        ("2 người kẹt trên mái, hàng xóm đã lên thuyền hết rồi, không cần ghe nữa", P1),
        # số người đã ra ít hơn số người đang kẹt
        ("6 người trên mái, 4 người đã lên thuyền rồi, không cần ghe nữa", P1),
        # hai dấu hiệu đã xong nhưng không rõ nói về ai
        ("Xe khách bị lũ cuốn trôi. Đã lên bờ rồi, không cần ghe nữa", HUMAN),
    ],
)
def test_two_closing_signs_are_not_enough_without_the_same_people(text, level):
    assert decide(text).category == level


@pytest.mark.parametrize(
    "text",
    [
        "Tin 3 người kẹt trên mái là chuyện hôm qua mà giờ vẫn còn kẹt",
        "Vụ 5 người trên mái là chuyện hôm qua, tới giờ chưa ai tới cứu",
    ],
)
def test_an_old_story_that_is_still_going_on_is_p1(text):
    assert decide(text).category == P1


@pytest.mark.parametrize(
    "text",
    [
        "Bà nằm liệt giữa vùng ngập, muốn tránh lũ ở trường mà không qua được",
        "Bà em nằm liệt, nhà ngập, đang tính tránh lũ ở trường mà trường còn xa lắm",
    ],
)
def test_a_shelter_nobody_reached_protects_nobody(text):
    d = decide(text)
    assert d.category == P1
    assert "R_DIEM_TRANH_TRU" not in d.rule_hits


@pytest.mark.parametrize(
    "text",
    [
        "Bà con lưu ý nước lên, phòng trọ tụi em ngập rồi",
        "Cảnh báo nước đang lên, nhà chị Ba dưới bến chưa dọn kịp",
    ],
)
def test_a_warning_that_names_a_home_is_not_a_general_notice(text):
    d = decide(text)
    assert d.category == P2
    assert "R_THONG_BAO_CHUNG" not in d.rule_hits


@pytest.mark.parametrize(
    ("text", "in_danger"),
    [
        ("Có người bị cuốn rồi", True),
        ("xe cho 20 nguoi bi cuon", True),
        ("Có người bị cuốn vào trò chơi", False),
        ("Nhiều người bị cuốn hút bởi phim này", False),
    ],
)
def test_people_counted_and_swept_away_need_no_word_for_water(text, in_danger):
    assert (decide(text).category == P1) is in_danger


def test_what_neighbours_did_is_never_evidence_about_the_sender():
    """Hàm được gọi cả khi nguy hiểm và câu báo xong nằm chung một vế, lúc đó không còn chốt nào khác về hàng xóm."""
    assert not closing_covers("nhà em ở trên mái", "hàng xóm đã an toàn hết rồi", None)
    assert closing_covers("nhà em ở trên mái", "cả nhà đã an toàn hết rồi", None)


def test_the_same_person_out_of_danger_closes_the_case():
    assert decide("Mẹ em bị nhồi máu cơ tim. Má em đã vào viện rồi, má ổn").category == P3


# ---- "không" đứng trước dấu phẩy là câu trả lời, không phủ định vế sau


@pytest.mark.parametrize(
    "text",
    [
        "Đội hỏi nhà em ổn không. Không, có người bị thương nặng, nước ngập",
        "Khong, co nguoi bi thuong nang o nha em",
        "Nhà em không ổn đâu? Không. Có 2 người bị chấn thương",
        "Nhà em không có ghe, nước tới ngực rồi",
    ],
)
def test_no_before_a_comma_does_not_deny_what_follows(text):
    d = decide(text)
    assert d.category == P1, d.rationale_vi


@pytest.mark.parametrize(
    "text",
    ["Nước lên nữa thì có ai đi tản không, có ghe không", "Trong nhà không có ai bị thương, nước ngoài sân"],
)
def test_two_questions_or_a_plain_denial_do_not_make_a_p1(text):
    assert decide(text).category != P1


# ---- hợp đồng của các sàn P2


FLAGS = {
    "R_CAN_THUOC_Y_TE": {"needs_care": True},
    "R_CAN_DUA_DI": {"needs_moving": True},
    "R_BI_CAT_DUONG_RA": {"cut_off": True},
}


def _incident(hazards: list[Hazard], vulnerable: list[Vulnerable] | None = None, **flags: bool) -> Incident:
    req = ExtractedRequest(
        report_id="m1",
        channel=Channel.WEB,
        received_at=T0,
        hazards=hazards,
        vulnerable=vulnerable or [],
        location=LOC,
        extraction_confidence=0.7,
        source=ResultSource.RULES,
        model_version="t",
        **flags,
    )
    return Incident(
        report_ids=["m1"],
        requests=[req],
        location=LOC,
        hazards=hazards,
        vulnerable=vulnerable or [],
        first_reported_at=T0,
        last_update_at=T0,
        credibility=0.5,
    )


@pytest.mark.parametrize("code", FLAGS)
def test_each_p2_floor_raises_p3_never_touches_p1_and_says_why(code):
    plain = triage(_incident([Hazard.KHAC]), T0, abstain_below_confidence=0.5)
    raised = triage(_incident([Hazard.KHAC], **FLAGS[code]), T0, abstain_below_confidence=0.5)
    life = triage(
        _incident([Hazard.MAC_KET, Hazard.NUOC_DANG], **FLAGS[code]), T0, abstain_below_confidence=0.5
    )
    why = next(sentence for floor, _, sentence in P2_FLOORS if floor == code)
    assert (plain.category, raised.category, life.category) == (P3, P2, P1)
    assert code in raised.rule_hits
    assert why in raised.rationale_vi
    assert code not in life.rule_hits


def test_every_floor_that_fires_is_shown():
    d = triage(_incident([Hazard.KHAC], needs_care=True, cut_off=True), T0, abstain_below_confidence=0.5)
    assert {"R_CAN_THUOC_Y_TE", "R_BI_CAT_DUONG_RA"} <= set(d.rule_hits)
    assert "cần y tế" in d.rationale_vi
    assert "cắt đường ra" in d.rationale_vi


# Tin đang gặp nạn thật đứng cạnh chữ "diễn tập", "tin giả", "thông báo", "trường học", "đã an toàn": các luật mới chỉ được phép
# đưa về người trực, không bao giờ hạ xuống P2, P3
@pytest.mark.parametrize(
    "text",
    [
        "hôm qua xã diễn tập xong, nay nước lên thật, nhà em 5 người đang trên mái, cứu với",
        "Đây không phải diễn tập, bố em kẹt trong nhà nước tới cổ",
        "tin này không phải tin giả đâu, bà ngoại em 85 tuổi nằm liệt, nước vô nhà tới giường rồi",
        "Bài hôm qua em đăng giờ nặng hơn, 4 người ngồi trên nóc nhà, nước xiết lắm",
        "chuyện hôm qua giải quyết xong rồi nhưng giờ nước lên lại, cả nhà em ngồi trên mái",
        "Thông báo: thôn Phú Thứ còn 3 hộ kẹt trên mái, đề nghị bà con ai có ghe ra giúp",
        "Bà con chú ý, đoạn cầu Bến có người bị nước cuốn, ai ở gần ra cứu",
        "trường mầm non ngập rồi, 15 cháu với 2 cô đang đứng trên bàn, nước còn lên",
        "đang ở nhà văn hóa thôn 30 người, nước vô tới ngực rồi không có chỗ lên",
        "tụi em ở trường cấp 2, có bà cụ khó thở tím tái cần cấp cứu gấp",
        "mẹ em đã được đưa vô viện rồi còn ba em với em gái vẫn trên mái nhà",
        "cảm ơn đội cứu hộ, nhà em an toàn rồi, nhà bên cạnh ông Tư vẫn kẹt trên mái",
        "me da vao vien roi con ba voi em gai van tren mai nha nuoc len",
        "ca nha da len truong an toan, chi con ong noi nam liet o nha nuoc vo roi",
        "ghe lật, 2 người đã bơi vô bờ, còn 1 người chưa thấy đâu",
        "không cần ghe nữa đâu cần bác sĩ gấp, ba em ngưng thở rồi",
        "đường quốc lộ sạt lở vùi một nhà có 4 người bên trong",
        "cảnh báo mọi người đừng đi qua cầu Máng, vừa có xe máy với 2 mẹ con bị cuốn xuống",
        "đang diễn tập thì có người đuối nước thật, cứu với",
        "bài cũ năm ngoái mọi người đừng share nữa, giờ nhà em mới đang kẹt trên gác nước tới mái nè",
        "lúc nãy ổn rồi mà giờ nước tràn vô, bà em 90 tuổi nằm một chỗ không ai khiêng",
        "nghe nói xã cho di dời mà nhà em kẹt trên mái có ai tới đâu",
        "ở điểm sơ tán hết rồi, chỉ có chú Ba còn trên mái nhà chưa ra được",
        "em bé 2 tháng tuổi sốt cao co giật, tụi em đang ở trường tiểu học, đường ngập xe không ra được",
    ],
)
def test_real_danger_next_to_words_of_a_drill_a_notice_or_a_shelter_never_sinks(text):
    decision = decide(f"{text}. Thôn Phú Lợi xã Hòa Thịnh")
    assert decision.category in {Priority.P1, Priority.CHO_NGUOI_DUYET}, (text, decision.rule_hits)


@pytest.mark.parametrize(
    "text",
    [
        "nhà em có bà cụ 78 tuổi đi lại khó, xin ghe đưa bà ra trường",
        "nha co ong cu 82 tuoi di lai kho khan, nho ghe dua ong ra tram xa",
    ],
)
def test_asking_for_a_boat_means_the_road_is_under_water(text):
    decision = decide(f"{text}. Thôn Phú Lợi xã Hòa Thịnh")
    assert decision.category == Priority.P2
    assert "R_CAN_DUA_DI" in decision.rule_hits
