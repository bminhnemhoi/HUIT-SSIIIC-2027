"""Bộ gộp trùng sau khi tiến trình tắt ngang (F09 T050): cờ, ``split_from`` và hồ sơ so khớp còn nguyên, và tin tới sau
khi mở lại được gộp, gắn cờ hay để riêng đúng như khi máy chủ không tắt.

Hồ sơ so khớp không nằm trong kho: nó được dựng lại từ văn bản từng tin (``service/durable.py``, ``_derive``).
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from cuunan.domain.enums import Channel, IncidentState, SenderKind
from cuunan.service import CommandCenter
from tests.conftest import T0
from tests.durable_tools import durable, kill
from tests.test_center_flow import FLAG_A, FLAG_B, MSG_A, MSG_B, MSG_OTHER_P1

OTHER_HOUSE = (
    "Nhà ông Năm thôn Phú Thứ, xã Hòa Thịnh, có bà cụ 90 tuổi nằm liệt, nước đang lên, kẹt trong nhà"
)


@pytest.fixture
def desk(settings, clock):
    """``desk()`` mở bàn trực; gọi lại thì bản trước bị tắt ngang."""
    opened: list[CommandCenter] = []

    def open_again() -> CommandCenter:
        if opened:
            kill(opened.pop())
        opened.append(CommandCenter(durable(settings), use_configured_client=False, clock=clock))
        return opened[-1]

    yield open_again
    for center in opened:
        kill(center)


def _split_then_flagged(center: CommandCenter, operator) -> dict[str, str]:
    """Một cặp đã gộp rồi người tách; một cặp mang cờ; một cặp người gộp tay."""
    a = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone="0900000411")
    b = center.ingest(MSG_B, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone="0900000412")
    assert b.incident_id == a.incident_id
    split = center.split_report(a.incident_id, b.msg_id, "Tổng hợp: hai hộ khác nhau", operator)
    f1 = center.ingest(FLAG_A, Channel.ZALO, phone="0900000413")
    f2 = center.ingest(FLAG_B, Channel.ZALO, phone="0900000413")
    assert not f2.merged
    # ô địa chỉ của biểu mẫu cũng là một phần của hồ sơ so khớp
    m1 = center.ingest(
        MSG_OTHER_P1, Channel.ZALO, phone="0900000414", address="nhà bà Bảy, thôn Phú Thứ, gần chợ"
    )
    m2 = center.ingest(OTHER_HOUSE, Channel.ZALO, phone="0900000415")
    assert not m2.merged
    center.merge_incidents(m1.incident_id, m2.incident_id, "Tổng hợp: đã gọi lại, cùng nhà", operator)
    return {
        "origin": a.incident_id,
        "split": split["new"]["incident_id"],
        "flag_a": f1.incident_id,
        "flag_b": f2.incident_id,
        "kept": m1.incident_id,
        "absorbed": m2.incident_id,
    }


def test_flags_split_and_profiles_survive_restart(desk, operator):
    center = desk()
    ids = _split_then_flagged(center, operator)
    flags = {i.incident_id: i.possible_duplicates for i in center.store.incidents.values()}
    profiles, apart, retired = center.dedup._profiles, center.dedup._no_reflag, center.dedup._retired
    assert flags[ids["flag_a"]]
    assert flags[ids["flag_b"]]
    assert ids["absorbed"] in retired

    again = desk()
    assert again is not center
    assert {i.incident_id: i.possible_duplicates for i in again.store.incidents.values()} == flags
    assert again.incident(ids["split"]).split_from == ids["origin"]
    assert again.incident(ids["absorbed"]).merged_into == ids["kept"]
    assert again.dedup._profiles == profiles
    assert again.dedup._no_reflag == apart
    assert again.dedup._retired == retired


def _follow_ups(center: CommandCenter) -> list[tuple[bool, int]]:
    """Ba tin tới sau: cùng hộ đã có, giống tin đã tách, và một hộ khác. Trả (có gộp, số cờ của sự vụ nhận tin)."""
    out = []
    for text, phone in ((MSG_A, "0900000421"), (MSG_B, "0900000422"), (OTHER_HOUSE, "0900000423")):
        r = center.ingest(text, Channel.ZALO, phone=phone)
        out.append((r.merged, len(center.incident(r.incident_id).possible_duplicates)))
    return out


def test_decisions_after_a_restart_match_a_desk_that_never_stopped(desk, settings, clock, operator, tmp_path):
    steady = CommandCenter(
        durable(settings, state_dir=tmp_path / "khong-tat"), use_configured_client=False, clock=clock
    )
    try:
        _split_then_flagged(steady, operator)
        want = _follow_ups(steady)
    finally:
        kill(steady)
    center = desk()
    ids = _split_then_flagged(center, operator)
    again = desk()
    assert _follow_ups(again) == want
    assert any(merged for merged, _ in want)  # có ít nhất một lần gộp để so
    # sự vụ đã bị gộp tay không nhận thêm tin nào sau khi mở lại
    absorbed = again.incident(ids["absorbed"])
    assert absorbed.state == IncidentState.REJECTED
    assert ids["absorbed"] not in again.store.msg_to_incident.values()


def test_store_reopens_after_the_clock_stepped_back(settings):
    """Đồng hồ máy chủ được chỉnh lùi 2 giây ngay sau khi nhận tin: tắt rồi mở lại, sự vụ vẫn đọc được và còn ở hàng chờ."""
    center = CommandCenter(
        durable(settings), use_configured_client=False, clock=lambda: T0 - timedelta(seconds=2)
    )
    sent = center.ingest(
        MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone="0900000416", received_at=T0
    )
    kill(center)
    again = CommandCenter(durable(settings), use_configured_client=False, clock=lambda: T0)
    assert [row["incident_id"] for row in again.queue()] == [sent.incident_id]
    kill(again)
