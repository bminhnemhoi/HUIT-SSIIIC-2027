"""Hai hộ cùng thôn không bao giờ tự nhập thành một (F09 AC-F09-02, AC-F09-25): số nhà, tên người, cùng một số điện thoại."""

import re
import sys
from collections import Counter
from datetime import timedelta
from pathlib import Path

import pytest
import yaml

from cuunan.domain.enums import Channel, LocationResolution, Vulnerable
from cuunan.fusion.dedup import FlagKind, MatchKind
from cuunan.fusion.reasons import ReasonCode, ledger_codes
from tests.conftest import T0
from tests.test_dedup import SAME, _dedup, _req, _seen

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CASES = yaml.safe_load((ROOT / "eval" / "cases" / "cap-ho.yaml").read_text(encoding="utf-8"))


def test_the_pairs_cover_both_sides_and_carry_no_phone_number():
    labels = Counter(c["vars"]["same_household"] for c in CASES)
    assert set(labels) == {"KHONG", "CO"}
    assert min(labels.values()) >= 40
    said = " ".join(c["vars"][k] for c in CASES for k in ("text_a", "text_b"))
    assert not re.search(r"\d{6,}", said)


def _pair(first, second, *, addresses=(None, None), contacts=("pii://contact/1", "pii://contact/2"), **kw):
    """Quyết định cho tin thứ hai, 25 phút sau tin thứ nhất, cùng xã."""
    d = _dedup()
    inc = _seen(d, "a", first, contact=contacts[0])
    d.remember(inc.incident_id, "", addresses[0])
    later = T0 + timedelta(minutes=25)
    return d.decide(_req("b", contact=contacts[1], at=later, **kw), second, [inc], addresses[1])


def _flag(decision):
    assert decision.kind == MatchKind.CO, decision
    [flag] = decision.candidates
    return flag


HOUSES = [
    (
        "Nhà số 6 thôn Phú Hữu xã Hòa Thịnh nước lên tới ngực, 2 người trên gác",
        "nhà số 14 thôn Phú Hữu xã Hòa Thịnh nước lên tới ngực rồi, 2 người trên gác",
    ),
    (
        "Hẻm 12/3 Lê Lợi nước sâu hơn mét, nhà có bé nhỏ, xin xuồng",
        "Hẻm 12/7 Lê Lợi nước sâu hơn mét, nhà có bé nhỏ, xin xuồng gấp",
    ),
    (
        "14 đường Bà Triệu ngập hơn mét, 2 vợ chồng già hết nước uống",
        "14 đường Trần Phú ngập hơn mét, 2 vợ chồng già hết nước uống",
    ),
]


@pytest.mark.parametrize(("first", "second"), HOUSES)
@pytest.mark.parametrize("swap", [False, True])
def test_two_house_numbers_are_flagged_with_the_reason_never_merged(first, second, swap):
    flag = _flag(_pair(second, first) if swap else _pair(first, second))
    assert flag.kind == FlagKind.KHAC_NGUOI
    why = flag.reasons[-1]
    assert why.startswith(("khác số nhà (", "khác tên đường"))
    assert set(ledger_codes([why])) <= {"khac_so_nha", "khac_duong"}


def test_house_number_in_the_address_box_keeps_two_houses_apart():
    said = "Nước lên tới cửa sổ, cả nhà đứng trên bàn, xin xuồng vô đón"
    flag = _flag(
        _pair(said, said, addresses=("Số 9, thôn Mỹ Xuân, Hòa Thịnh", "31, thôn Mỹ Xuân, Hòa Thịnh"))
    )
    assert "khác số nhà" in flag.reasons[-1]


def test_the_same_house_number_brings_two_reports_together_and_says_so():
    decision = _pair(
        "Số nhà 14 đường Nguyễn Trãi, nước ngập tới cổ, trong nhà 4 người",
        "Nhà 14 Nguyễn Trãi ngập sâu lắm, 4 người còn kẹt, em ở xa gọi không được",
        people=4,
    )
    assert decision.kind == MatchKind.GOP
    assert any("số nhà 14" in r for r in decision.target.reasons)
    assert "cung_so_nha" in ledger_codes(decision.target.reasons)


def test_the_same_number_without_a_common_place_is_no_evidence():
    """Xã nào cũng có nhà số 6: chưa rõ xã, không chung thôn hay đường thì trùng số nhà không cộng điểm."""
    decision = _pair("Nhà số 6 nước ngập bếp", "nhà số 6 có người bệnh nằm trên giường", commune=None)
    assert "cung_so_nha" not in ledger_codes(r for f in decision.candidates for r in f.reasons)
    assert decision.kind != MatchKind.GOP


def test_two_names_at_one_house_number_are_one_household():
    decision = _pair(
        "Nhà anh Sơn số 8 thôn Mỹ Lâm, nước ngập bàn học, hai cháu nhỏ",
        "Nhà chị Hiền số 8 thôn Mỹ Lâm, hai cháu nhỏ, nước ngập hết bàn học",
    )
    assert decision.kind == MatchKind.GOP


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("Nhà ông Tư thôn Phú Hữu, nước tới mái, 2 người", "Nhà ông Ba thôn Phú Hữu, nước tới mái, 2 người"),
        ("Nhà anh Minh thôn Phú Hữu, nước vô tới bàn", "Nhà anh Thành thôn Phú Hữu, nước vô tới bàn"),
        ("nhà ông tư thôn cảnh tịnh nước ngập lút cửa", "nhà ông hai thôn cảnh tịnh nước ngập lút cửa"),
        ("nha chu sau thon phuoc thanh nuoc chay xiet", "nha chu bay thon phuoc thanh nuoc chay xiet"),
        ("NHA BA TAM THON MY LAM NUOC NGAP TOI MAI", "NHA BA MUOI THON MY LAM NUOC NGAP TOI MAI"),
    ],
)
def test_two_named_neighbours_are_flagged_without_their_names(first, second):
    flag = _flag(_pair(first, second, people=2))
    assert flag.kind == FlagKind.KHAC_NGUOI
    assert "khac_nguoi_duoc_neu" in ledger_codes(flag.reasons)
    said = " ".join(flag.reasons).lower()
    assert not re.search(r"\b(?:ong|ông|anh|chu|ba|bà) (?:tu|ba|tư|hai|minh|thanh|sau|bay|tam|muoi)\b", said)


def test_hamlets_that_end_with_thanh_are_not_cut_short():
    """ "Thành" cuối tên thôn từng bị đọc là "thành phố": Phước Thành còn "Phước", rồi khớp với Phước Mỹ."""
    first = "Thôn Phước Thành xã Hòa Thịnh, có bà cụ 80 tuổi nằm liệt, nước tới giường"
    second = "Thôn Phước Mỹ xã Hòa Thịnh, có bà cụ 80 tuổi nằm liệt, nước tới giường"
    decision = _pair(first, second)
    assert decision.kind == MatchKind.MOI
    assert _pair(first, first.lower()).kind == MatchKind.GOP


# --- Hai số chỉ chung nơi ở và cảnh ngập: gắn cờ. Muốn gộp phải có một điều riêng của hộ, hoặc hai điều yếu hơn


@pytest.mark.parametrize(
    ("first", "second", "kw"),
    [
        (
            "Thôn Phú Thứ xã Hòa Thịnh nước ngập tới mái, cả nhà đang ngồi trên nóc, cứu với",
            "Cứu với, cả nhà em ngồi trên nóc rồi, thôn Phú Thứ xã Hòa Thịnh nước ngập tới mái",
            {},
        ),
        (
            "Nhà gần chợ thôn Phú Hữu, xã Hòa Thịnh, nước tràn vô nhanh quá chạy không kịp",
            "Nhà em gần chợ, thôn Phú Hữu xã Hòa Thịnh, nước tràn vô nhanh, đồ đạc chạy không kịp",
            {},
        ),
        (
            "vo con toi o thon My Dien xa Hoa Thinh, nc len ko ai giup, toi dang di lam xa",
            "vo con e o thon My Dien xa Hoa Thinh nc len ma ko ai giup, e dang chay tau ngoai khoi",
            {},
        ),
        (
            "Khu phố 2 phường Phú Lâm nhà em 4 người, nước ngập gần nóc tủ, không có gác",
            "Nhà 4 người ở khu phố 2 phường Phú Lâm, nước ngập gần nóc tủ rồi, không có gác leo",
            {"people": 4},
        ),
        (
            "Nhà thôn Mỹ Lâm đang trú tạm trên rẫy keo, trời lạnh quá, củi ướt hết",
            "nhà em thôn Mỹ Lâm trú tạm trên rẫy keo rồi, trời lạnh quá, củi ướt hết trơn",
            {},
        ),
    ],
    ids=["canh ngap", "cung moc", "cung kieu nguoi than", "cung so nguoi", "cung cau chuyen"],
)
def test_one_thing_a_neighbour_also_has_is_flagged_not_merged(first, second, kw):
    flag = _flag(_pair(first, second, **kw))
    assert flag.kind == FlagKind.VUNG_BIEN
    assert "thieu_bang_chung" in ledger_codes(flag.reasons)


@pytest.mark.parametrize(
    ("first", "second", "kw"),
    [
        (
            "Hai mẹ con kẹt trên mái gần chợ, thôn Phú Hữu, nước chảy xiết",
            "Mẹ con nhà gần chợ thôn Phú Hữu kẹt trên mái, nước chảy xiết lắm",
            {},
        ),
        (
            "2 mẹ con ngồi trên mái nhà gần chợ Hòa Thịnh, điện thoại sắp hết pin",
            "Chị em với bé 4 tuổi ngồi trên mái nhà từ tối tới giờ, gần chợ Hòa Thịnh, nhắn tin không trả lời nữa",
            {},
        ),
        (
            "Thôn Mỹ Lâm nước vô nhà, má em nằm liệt mấy năm nay, cần cáng",
            "Cần người khiêng bà nằm liệt giường ở thôn Mỹ Lâm ra, nước vô nhà rồi",
            {},
        ),
        (
            "Ông ngoại 86 tuổi ở thôn Mỹ Lâm đi lạc ngoài đồng từ chiều",
            "Thôn Mỹ Lâm: ông cụ chừng 85 tuổi đi lạc ngoài đồng, ông ngoại của bạn em",
            {},
        ),
    ],
    ids=["moc va nguoi than", "me va nguoi nha cung ke", "nam liet", "tuoi lech mot nam"],
)
def test_two_such_things_or_a_rare_condition_still_merge(first, second, kw):
    assert _pair(first, second, **kw).kind == MatchKind.GOP


def test_a_long_post_copied_to_another_group_still_merges():
    post = (
        "Cả nhà ơi ai có ghe vô thôn Phú Hữu Hòa Thịnh cứu giùm gia đình ba mẹ con đang ngồi trên mái từ khuya, rung lắm rồi, "
        "điện thoại chỉ còn vài phần trăm, làm ơn gọi đội cứu hộ giúp"
    )
    assert _pair(post, "Chia sẻ giúp: " + post).kind == MatchKind.GOP


def test_similar_wording_counts_only_beside_a_reposted_message():
    """Bài "share mạnh" vốn là bản chép của một tin khác; hai người tự viết thì câu chữ giống nhau không nói gì."""
    said = "ông cụ ngồi trên nóc nhà kêu cứu ở Hòa Thịnh, nước cuồn cuộn"
    d = _dedup()
    shared, own = (
        _seen(d, "a", f"Mọi người xem video này, {said}"),
        "Ông cụ vẫn ngồi trên nóc nhà ở Hòa Thịnh, nước cuồn cuộn",
    )
    shared.vulnerable = [Vulnerable.NGUOI_GIA]
    req = _req("b", vulnerable=[Vulnerable.NGUOI_GIA])
    assert d.decide(req, own, [shared]).kind == MatchKind.CO
    shared.requests[0] = shared.requests[0].model_copy(update={"is_reshare": True})
    assert d.decide(req, own, [shared]).kind == MatchKind.GOP


# Còn gộp nhầm: hai nhà trong một thôn cùng có mẹ 80 tuổi; cùng ba má và hai người; cùng 5 người và có trẻ em
STILL_MERGED = {"CH-036", "CH-037", "CH-043"}


def test_no_development_pair_of_two_households_is_merged_beyond_the_known_three():
    from eval.household_pairs import make_center, outcome

    center = make_center()
    merged = Counter()
    wrong = set()
    for case in CASES:
        v = case["vars"]
        if outcome(center, v, same_phone=False, reverse=False)[0] == "gop":
            merged[v["same_household"]] += 1
            if v["same_household"] == "KHONG":
                wrong.add(case["description"].split()[0])
    assert wrong <= STILL_MERGED
    assert merged["CO"] >= 42  # đo 24/12: 42 trên 51


# --- Luật R3: cùng một số. Tình nguyện viên báo nhà số 6 rồi nhà số 14


def test_a_volunteer_reporting_two_house_numbers_gets_two_incidents():
    for first, second in HOUSES:
        flag = _flag(_pair(first, second, contacts=(SAME, SAME)))
        assert flag.kind == FlagKind.CUNG_SO_KHAC_HO
        assert flag.reasons[-1].codes[0] in {ReasonCode.KHAC_SO_NHA, ReasonCode.KHAC_DUONG}


def test_a_new_house_number_after_a_named_household_is_flagged():
    """Hộ đã báo có tên người, tin sau kể chuyện ở một số nhà: không có gì chung, nên không chìm vào sự vụ đầu."""
    flag = _flag(
        _pair(
            "Nhà ông Tư bị ngập, 2 người",
            "Nhà số 14 đường Lê Lợi, 5 người kẹt trên gác",
            contacts=(SAME, SAME),
            people=5,
        )
    )
    assert "thieu_bang_chung" in ledger_codes(flag.reasons)


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (
            "Cứu với, 3 người kẹt trên mái",
            "nhà em số 14 đường Nguyễn Huệ, nước vẫn lên",
        ),  # tin đầu chưa nêu hộ
        ("Nhà số 14 đường Nguyễn Huệ, 3 người kẹt", "nhà số 14 nước lên tới cổ rồi"),
        ("Nhà số 14 đường Nguyễn Huệ, 3 người kẹt", "nước lên tới cổ rồi, chưa ai tới"),
        ("Nhà số 14 thôn Phú Hữu, 3 người kẹt", "Em ghi nhầm, nhà số 16 thôn Phú Hữu mới đúng"),
    ],
)
def test_updates_about_the_same_house_from_one_phone_still_merge(first, second):
    assert _pair(first, second, contacts=(SAME, SAME)).kind == MatchKind.GOP


def test_a_house_number_alone_completes_the_household_already_reported():
    d = _dedup()
    inc = _seen(d, "a", "Nhà bà H. bị ngập", contact=SAME)
    req = _req("b", contact=SAME, at=T0 + timedelta(minutes=5)).model_copy(update={"hazards": []})
    assert d.decide(req, "số nhà 14 nha anh", [inc]).kind == MatchKind.GOP


# --- Trên bàn trực: hai số điện thoại, hai hộ, hai sự vụ


@pytest.mark.parametrize("phones", [("0900000411", "0900000412"), ("0900000411", "0900000411")])
def test_the_desk_keeps_two_houses_and_the_ledger_says_why_without_the_number(center, phones):
    ids = [
        center.ingest(text, Channel.WEB, T0 + timedelta(minutes=20 * i), phone=phone).incident_id
        for i, (text, phone) in enumerate(zip(HOUSES[0], phones, strict=True))
    ]
    assert len(set(ids)) == 2
    [flag] = center.incident(ids[1]).possible_duplicates
    assert flag.incident_id == ids[0]
    assert "khác số nhà" in flag.reasons[-1]
    [entry] = [e for e in center.ledger if e.action == "DEDUP_FLAG"]
    assert "khac_so_nha" in entry.payload["reasons"]
    assert "14" not in str(entry.payload["reasons"])
    assert not [e for e in center.ledger if e.action == "MERGE"]
    assert center.incident(ids[0]).location.resolution != LocationResolution.KHONG_RO
