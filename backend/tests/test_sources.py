"""F10 US5: đếm nguồn theo người quan sát gốc (T021–T024, T043; AC-F10-12, 13, 14, 19).

Dữ liệu tổng hợp; số điện thoại dạng 0900000xxx.
"""

import json
from itertools import combinations
from pathlib import Path

import pytest
import yaml

from cuunan.domain.enums import CallbackResult, Channel, EvidenceType, Priority, SenderKind
from cuunan.domain.models import EvidenceItem, SourceExclusion
from cuunan.fusion import credibility, merge_into, new_incident
from cuunan.fusion.sources import RELATIVE_ONLY_CAP, same_wording, tally_sources, text_fingerprint
from cuunan.nlp import fingerprint
from cuunan.service.center import CommandCenter
from tests.conftest import T0
from tests.test_dedup import _req

REPO = Path(__file__).resolve().parents[2]
SAME_TEXT = "Cứu với, nhà ở thôn Mỹ Xuân xã Hòa Thịnh nước lên tới mái nhà, có 3 người"


def _said(rid: str, text: str, contact: str, kind: SenderKind = SenderKind.KHONG_RO, at=T0):
    return _req(rid, contact=contact, at=at).model_copy(
        update={"sender_kind": kind, "text_fingerprint": fingerprint(text)}
    )


def _incident(*reqs):
    inc = new_incident(reqs[0])
    for r in reqs[1:]:
        merge_into(inc, r, r.received_at)
    return inc


def test_relatives_only_capped_at_two_sources():
    relatives = [_said(f"r{i}", f"tin người thân số {i}", f"c{i}", SenderKind.NGUOI_THAN) for i in (1, 2, 3)]
    inc = _incident(*relatives)
    tally = tally_sources(inc)
    assert (tally.direct, tally.indirect) == (0, 3)
    assert credibility(inc)[1]["nguon_doc_lap"] == RELATIVE_ONLY_CAP  # không vượt mức của hai nguồn

    merge_into(inc, _said("v", "tôi đang trên mái", "c9", SenderKind.NAN_NHAN), T0)
    assert tally_sources(inc).direct == 1
    assert credibility(inc)[1]["nguon_doc_lap"] == 1.0  # có một nguồn trực tiếp thì tính đủ


def test_identical_text_counts_once():
    marked = "Cứu với, nhà ông Tư thôn Phú Thứ nước lên tới nóc"
    plain = "cuu voi, nha ong Tu thon Phu Thu nuoc len toi noc"
    inc = _incident(_said("r1", marked, "c1"), _said("r2", plain, "c2"))
    tally = tally_sources(inc)
    assert inc.independent_sources == 1
    assert tally.direct + tally.indirect == 1
    assert tally.excluded == {"r2": SourceExclusion.TRUNG_CHU}


def _send(center: CommandCenter, phone: str, text: str = SAME_TEXT) -> str:
    return center.ingest(text, Channel.SMS, phone=phone).incident_id


def _flags(center: CommandCenter) -> list:
    return [e for e in center.ledger if e.action == "SOURCE_FLAG"]


def test_burst_from_new_numbers_labelled_dong_loat(center, clock):
    first = _send(center, "0900000301")
    before = center.incident(first).triage.category
    for phone in ("0900000302", "0900000303"):
        clock.advance(minutes=3)
        _send(center, phone)

    inc = center.incident(first)
    assert len(inc.report_ids) == 3
    assert set(inc.excluded_reports.values()) == {SourceExclusion.DONG_LOAT}
    assert inc.independent_sources == 0  # không cộng vào số nguồn
    assert inc.triage.category == before == Priority.P1  # nhãn không hạ mức
    assert center.incident_detail(first)["source_flags"] == [
        {"kind": "dong_loat", "reports": 3, "report_ids": inc.report_ids}
    ]
    [entry] = _flags(center)
    assert entry.payload == {"kind": "dong_loat", "report_ids": inc.report_ids}
    triage = [e for e in center.ledger if e.action == "TRIAGE" and e.incident_id == first][-1]
    assert triage.payload["sources"] == {"direct": 0, "indirect": 0, "excluded": 3}


@pytest.mark.parametrize(("phones", "gap"), [(2, 1), (3, 6)], ids=["hai_so", "ngoai_cua_so_10_phut"])
def test_no_burst_below_threshold_or_outside_window(center, clock, phones, gap):
    ids = []
    for i in range(phones):
        ids.append(_send(center, f"090000031{i}"))
        clock.advance(minutes=gap)
    assert not _flags(center)
    assert not center.incident(ids[0]).excluded_reports


def test_number_that_already_wrote_in_this_wave_is_not_new(center, clock):
    _send(center, "0900000321", "Đường vào thôn Phú Thứ xã Hòa Đồng ngập sâu")
    for phone in ("0900000321", "0900000322", "0900000323"):
        clock.advance(minutes=1)
        last = _send(center, phone)
    assert not _flags(center)
    assert not center.incident(last).excluded_reports


def test_split_keeps_the_burst_label(center, clock, operator):
    first = _send(center, "0900000331")
    for phone in ("0900000332", "0900000333"):
        clock.advance(minutes=1)
        _send(center, phone)
    moved = center.incident(first).report_ids[-1]
    out = center.split_report(first, moved, "tách để thử", operator)

    new = center.incident(out["new"]["incident_id"])
    assert new.excluded_reports == {moved: SourceExclusion.DONG_LOAT}
    assert new.independent_sources == 0
    origin = center.incident(first)
    assert moved not in origin.excluded_reports
    assert origin.independent_sources == 0


def _false_then_again(center: CommandCenter, clock, operator) -> str:
    first = center.ingest(
        "Cứu nước lên tới mái nhà ở thôn Mỹ Xuân xã Hòa Thịnh", Channel.SMS, phone="0900000201"
    )
    center.record_callback(first.incident_id, CallbackResult.SAI_THONG_TIN, "không có ai kẹt", operator)
    clock.advance(minutes=30)
    return center.ingest(
        "Cứu, nước lên tới mái ở thôn Phú Thứ xã Hòa Đồng", Channel.SMS, phone="0900000201"
    ).incident_id


def test_false_history_flag_is_off_until_legal_review(center, clock, operator):
    """research.md R-09: hồ sơ hành vi của một số liên lạc, Vai A rà căn cứ trước khi bật."""
    again = _false_then_again(center, clock, operator)
    assert not center.incident(again).excluded_reports
    assert not _flags(center)


def test_false_history_flag_is_shown_to_the_desk_only(settings, clock, operator):
    on = settings.model_copy(update={"credibility_false_report_flag": True})
    center = CommandCenter(on, use_configured_client=False, clock=clock)
    again = _false_then_again(center, clock, operator)

    inc = center.incident(again)
    assert set(inc.excluded_reports.values()) == {SourceExclusion.BAO_SAI}
    assert inc.independent_sources == 0
    desk = center.incident_detail(again)
    assert [f["kind"] for f in desk["source_flags"]] == ["so_tung_bao_sai"]
    assert any(e["action"] == "SOURCE_FLAG" for e in desk["ledger"])

    other = center.incident_detail(again, show_text=False)  # vai đội hay quản trị
    assert other["source_flags"] == []
    assert not any(e["action"] == "SOURCE_FLAG" for e in other["ledger"])
    row = next(r for r in center.callback_queue(operator) if r["incident_id"] == again)
    assert row["flags"] == ["so_tung_bao_sai"]
    listed = next(r for r in center.queue(None) if r["incident_id"] == again)
    assert "so_tung_bao_sai" not in str(listed)


# --- Phát hiện từ rà mã 24/12.


@pytest.mark.parametrize(
    "text",
    [
        "Cứu với, gọi [SĐT]",  # dấu che số không phải lời người nói
        "[Tin không đọc được nội dung]",
        "[Vị trí ghim] [Tin thoại không tải được]",
        "[Tin thoại quá lớn, không nhận được]",
    ],
)
def test_system_labels_and_phone_masks_are_not_a_fingerprint(text):
    """Ba hộ khác nhau gửi các tin này không được thành một người hay một đợt "đồng loạt"."""
    assert text_fingerprint(text) is None


def test_labels_do_not_change_the_fingerprint_of_real_words():
    assert text_fingerprint(f"[Vị trí ghim] {SAME_TEXT} [SĐT]") == text_fingerprint(SAME_TEXT)


def test_message_without_fingerprint_is_not_reported_as_same_text():
    def bare(rid, contact):
        return _req(rid, contact=contact, at=T0)

    reqs = [bare("a", "c1"), _said("b", SAME_TEXT, "c1"), _said("c", SAME_TEXT, "c2"), bare("d", "c2")]
    tally = tally_sources(_incident(*reqs))
    assert tally.excluded == {"c": SourceExclusion.TRUNG_CHU}


def test_declared_relative_on_the_form_is_an_indirect_source(center):
    """Công dân chọn "Tôi báo giúp người thân" mà lời nhắn trung tính: vẫn là nguồn gián tiếp (AC-F10-12)."""
    text = "Nhà số 5 thôn Phú Thứ xã Hòa Đồng ngập tới mái, có 3 người"
    sent = center.ingest(text, Channel.WEB, phone="0900000311", sender_kind=SenderKind.NGUOI_THAN)
    tally = tally_sources(center.incident(sent.incident_id))
    assert (tally.direct, tally.indirect) == (0, 1)


def test_detail_says_why_a_message_did_not_add_a_source(center):
    first = _send(center, "0900000321")
    _send(center, "0900000322")
    view = center.incident_detail(first)["source_tally"]
    assert view["direct"] == 1
    assert list(view["excluded"].values()) == ["trung_chu"]


def test_split_keeps_on_site_confirmations_counted(center, operator):
    first = _send(
        center, "0900000331", "Cứu nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh, nước tới mái, 3 người, có bé 4 tuổi"
    )
    _send(
        center, "0900000332", "Cứu nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh, nước ngập mái rồi, bé 4 tuổi, 3 người"
    )
    inc = center.incident(first)
    assert len(inc.report_ids) == 2
    inc.evidence = [
        *inc.evidence,
        EvidenceItem(type=EvidenceType.NGUOI_TAI_CHO, source="to-truong-1", detail="xác nhận", at=T0),
    ]
    center.split_report(first, inc.report_ids[1], "hai hộ khác nhau", operator)
    assert center.incident(first).independent_sources == 2  # một người báo và một người tại chỗ


def test_merged_away_incident_is_not_flagged_again(center, clock, operator):
    absorbed = _send(center, "0900000341")
    kept = center.ingest(
        "Nước dâng nhanh ở thôn Phú Thứ xã Hòa Đồng, cả nhà 5 người đang kẹt", Channel.SMS, phone="0900000342"
    ).incident_id
    assert kept != absorbed
    center.merge_incidents(kept, absorbed, "cùng một hộ", operator)
    for phone in ("0900000343", "0900000344"):
        clock.advance(minutes=2)
        _send(center, phone)
    flagged = {e.incident_id for e in _flags(center)}
    assert flagged
    assert absorbed not in flagged


def test_quick_buttons_from_three_homes_are_not_a_burst(center, clock):
    """Ba hộ ở ba xã cùng bấm hai nút của biểu mẫu trong mười phút: ba nguồn thật, không phải một đợt "đồng loạt"."""
    text = "Nước lên tới mái. Có người già, trẻ nhỏ"
    for i, home in enumerate(("thôn Mỹ Xuân, xã Hòa Thịnh", "thôn Phú Thứ, xã Tây Hòa", "xã Hòa Xuân")):
        clock.advance(minutes=2)
        sent = center.ingest(text, Channel.WEB, phone=f"090000035{i}", address=home)
        assert center.incident(sent.incident_id).independent_sources == 1
    assert not _flags(center)


# ------------------------------------------------------------------ gần trùng chữ (T052, AC-F10-22, research.md R-11)
LONG_TEXT = "Cứu với, nhà ở thôn Mỹ Xuân xã Hòa Thịnh nước lên tới mái nhà, có 3 người đang ngồi trên nóc, má tui 84 tuổi nằm liệt"
EDITED = {
    "doi_hai_chu": LONG_TEXT.replace("Cứu với", "Giúp với").replace("nằm liệt", "liệt giường"),
    "them_dau_duoi": f"Mọi người ơi {LONG_TEXT} làm ơn giúp",
    "dao_ve_cau": (
        "Má tui 84 tuổi nằm liệt, cứu với, nhà ở thôn Mỹ Xuân xã Hòa Thịnh nước lên tới mái nhà, có 3 người đang ngồi trên nóc"
    ),
    "khong_dau": "giup voi, nha o thon My Xuan xa Hoa Thinh nuoc len toi mai nha, co 3 nguoi dang ngoi tren noc, ma toi 84 tuoi nam liet",
}


@pytest.mark.parametrize("copy", EDITED.values(), ids=EDITED.keys())
def test_a_copy_with_a_few_words_changed_adds_no_source(center, clock, copy):
    assert text_fingerprint(copy) != text_fingerprint(LONG_TEXT)  # dấu vân tay riêng nó không bắt được
    first = _send(center, "0900000401", LONG_TEXT)
    level = center.incident(first).triage.category
    clock.advance(minutes=2)
    assert _send(center, "0900000402", copy) == first

    inc = center.incident(first)
    assert inc.independent_sources == 1
    assert tally_sources(inc).excluded == {inc.report_ids[1]: SourceExclusion.TRUNG_CHU}
    assert inc.triage.category == level == Priority.P1  # chỉ đổi số nguồn, không đổi mức


def test_a_wave_of_edited_copies_is_labelled_dong_loat(center, clock):
    first = _send(center, "0900000411", LONG_TEXT)
    for i, copy in enumerate((EDITED["doi_hai_chu"], EDITED["them_dau_duoi"])):
        clock.advance(minutes=3)
        _send(center, f"090000042{i}", copy)
    inc = center.incident(first)
    assert set(inc.excluded_reports.values()) == {SourceExclusion.DONG_LOAT}
    assert inc.triage.category == Priority.P1


@pytest.mark.parametrize(
    "other",
    [
        LONG_TEXT.replace("3 người", "5 người"),  # khác số người: có thể là hộ bên cạnh
        "Nhà hàng xóm tui ở thôn Mỹ Xuân xã Hòa Thịnh nước lên tới mái rồi, thấy mấy người leo lên nóc kêu cứu",
    ],
    ids=["khac_so_nguoi", "loi_cua_nguoi_khac"],
)
def test_another_witness_still_counts(other):
    assert not same_wording(LONG_TEXT, other)
    assert not same_wording(other, LONG_TEXT)


def test_a_rerun_of_the_copy_keeps_one_source(center, clock, operator):
    """F03 T022: chạy lại tin chép cũng không được biến nó thành nguồn mới."""
    first = _send(center, "0900000431", LONG_TEXT)
    clock.advance(minutes=2)
    _send(center, "0900000432", EDITED["doi_hai_chu"])
    inc = center.incident(first)
    center.step_extract(inc.report_ids[1])
    center.step_fuse(inc.report_ids[1])
    assert center.incident(first).independent_sources == 1


def test_merging_two_incidents_by_hand_counts_the_copy_once(center, clock, operator):
    # không có gì riêng của hộ nên máy không tự gộp hai số khác nhau (F09 R2d); người trực gọi lại rồi gộp tay
    text = "Cứu với, thôn Mỹ Xuân xã Hòa Thịnh nước lên tới mái nhà rồi, cả nhà đang ngồi trên nóc, trời mưa lớn quá, ai có ghe vô giúp"
    kept = _send(center, "0900000441", text)
    clock.advance(minutes=2)
    other = _send(
        center,
        "0900000442",
        text.replace("Cứu với", "Giúp với")
        .replace("mưa lớn quá", "mưa to lắm")
        .replace("có ghe", "có xuồng"),
    )
    assert other != kept
    center.merge_incidents(kept, other, "cùng một nhà", operator)
    assert center.incident(kept).independent_sources == 1


def test_neighbours_describing_the_same_flood_are_not_copies():
    """Cặp khó của F09: tin ngắn của hai hộ cạnh nhau giống nhau tới 0,8. Chỉ tin chia sẻ lại mới là chép."""
    cases = yaml.safe_load((REPO / "eval" / "cases" / "cap-ho.yaml").read_text(encoding="utf-8"))
    close = [c["description"] for c in cases if same_wording(c["vars"]["text_a"], c["vars"]["text_b"])]
    assert close == ["CH-098 CO chia_se co_dau", "CH-099 CO chia_se khong_dau"]


def test_no_two_people_in_the_development_scenarios_look_like_a_copy():
    """Chống đếm thiếu: trong S1, S3, S5 chỉ tin chia sẻ lại mới gần trùng chữ với tin khác."""
    close = []
    for name in ("S1-dong-dak-lak-2025-11", "S3-lu-mien-trung-2025-10", "S5-anh-kem-tin-2025-11"):
        rows = (
            (REPO / "data" / "scenarios" / name / "messages.jsonl").read_text(encoding="utf-8").splitlines()
        )
        for a, b in combinations([json.loads(row) for row in rows], 2):
            if same_wording(a["text"], b["text"]):
                close.append((a["msg_id"], b["msg_id"]))
    assert close == [("S1-0044", "S1-0071")]  # S1-0071 là "[Chia se lai]" của S1-0044
