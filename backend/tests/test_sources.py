"""F10 US5: đếm nguồn theo người quan sát gốc (T021–T024, T043; AC-F10-12, 13, 14, 19).

Dữ liệu tổng hợp; số điện thoại dạng 0900000xxx.
"""

import pytest

from cuunan.domain.enums import CallbackResult, Channel, Priority, SenderKind
from cuunan.domain.models import SourceExclusion
from cuunan.fusion import credibility, merge_into, new_incident
from cuunan.fusion.sources import RELATIVE_ONLY_CAP, tally_sources
from cuunan.nlp import fingerprint
from cuunan.service.center import CommandCenter
from tests.conftest import T0
from tests.test_dedup import _req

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
