"""F38 T051, SC-006: phát lại S1 có sổ hộ, ghi hàng rà soát và độ phủ theo mốc giờ.

SC-006 [Mục tiêu]: ít nhất một hộ "mất liên lạc" có người không tự di chuyển được đứng đầu hàng rà soát TRƯỚC khi có tin kêu
cứu nào được gắn với hộ đó. Chạy với ``-s`` để in bảng mốc giờ cho quickstart.md bước 4. Chỉ bộ quy tắc, không mô hình,
không mạng. Đồng hồ đặt theo giờ kịch bản như ``ReplayRunner._send`` (``ingest`` rồi ``tick``).
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from cuunan.config import get_settings
from cuunan.domain.households import HouseholdState
from cuunan.replay.scenario import list_scenarios, load_scenario, settings_for
from cuunan.service import CommandCenter

S1 = "S1-dong-dak-lak-2025-11"
DATA = get_settings().data_dir  # dữ liệu thật của repo (đồ gá ``data_dir`` chỉ là bản sao rút gọn)
MILESTONES_H = (0, 1, 3, 6, 12, 24)


@pytest.mark.skipif(S1 not in list_scenarios(DATA), reason="chưa có S1")
@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="SC-006 chưa đạt trên S1 (đo 18/12/2026): thứ tự R-02 xếp cờ trước trạng thái nên S1-HH-0001 'chưa rõ' (thêm cờ "
    "nhà một tầng) luôn đứng trên S1-HH-0013 'mất liên lạc' từ +2 giờ 54 phút. Chờ Vai A chọn: đổi câu chuyện dữ liệu demo, "
    "đổi thứ tự R-02, hay giữ và ghi chưa đạt. Khi đạt thì ca này đỏ (strict) để cập nhật quickstart.md.",
)
def test_s1_lost_household_tops_review_before_any_report(settings):
    scenario = load_scenario(DATA, S1)
    now = [scenario.base_time]
    s = settings_for(settings.model_copy(update={"data_dir": DATA, "scenario": S1}), scenario)
    center = CommandCenter(s, use_configured_client=False, clock=lambda: now[0])
    hh = center.households

    def row(at: datetime) -> tuple[str, str, str, str]:
        queue = hh.review_queue(at)
        top = queue[0] if queue else None
        cov = hh.coverage(at)
        label = f"{top.household_id} · {top.state} · {top.reason_vi}" if top else "(trống)"
        return (
            f"+{(at - scenario.base_time) / timedelta(hours=1):g} giờ",
            label,
            cov.label_vi,
            str(len(queue)),
        )

    def linked(hid: str) -> bool:
        return any(lk.household_id == hid for iid in list(center.store.incidents) for lk in hh.links_for(iid))

    def lead_now(at: datetime) -> str | None:
        """Hộ đứng đầu nếu đó là hộ "mất liên lạc" có người không tự di chuyển được, chưa có tin nào gắn với hộ."""
        queue = hh.review_queue(at)
        if not queue or queue[0].state != HouseholdState.MAT_LIEN_LAC.value:
            return None
        top = queue[0].household_id
        return top if hh.household(top).cannot_self_move and not linked(top) else None

    table = [row(now[0])]
    hit = (lead_now(now[0]), now[0])
    marks = [scenario.base_time + timedelta(hours=h) for h in MILESTONES_H[1:]]
    for m in scenario.messages:
        at = scenario.at(m)
        while marks and marks[0] <= at:
            now[0] = marks.pop(0)
            center.tick()
            table.append(row(now[0]))
            if hit[0] is None:
                hit = (lead_now(now[0]), now[0])
        now[0] = at
        center.tick()  # hạn "ở lại, an toàn" tới trước tin này
        if hit[0] is None:
            hit = (lead_now(at), at)
        center.ingest(m.text, m.channel, at, sender_kind=m.sender_kind, source_ref=m.msg_id)
        center.tick()
    for mark in marks:
        now[0] = mark
        center.tick()
        table.append(row(mark))
        if hit[0] is None:
            hit = (lead_now(mark), mark)

    print(f"\nT051 (S1, {len(scenario.messages)} tin, chỉ quy tắc)")
    print("| Mốc giờ phát lại | Hộ đứng đầu hàng rà soát | Độ phủ | Số hộ trong hàng |")
    print("|---|---|---|---|")
    for cells in table:
        print("| " + " | ".join(cells) + " |")
    who, when = hit
    print(
        f"SC-006: {who or 'không có'} đứng đầu ở trạng thái mất liên lạc lúc {when.isoformat()}, chưa có tin nào gắn với hộ"
    )
    # SC-006 [Mục tiêu]: có ít nhất một hộ như vậy đứng đầu trước khi có tin kêu cứu nào gắn với hộ đó
    assert who is not None
