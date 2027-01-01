"""F32 T050, SC-005: phát lại S1 có sổ hộ; người chỉ huy mở một đợt điểm danh; bộ giả lập trả lời; độ phủ trước và sau.

SC-005 [Mục tiêu]: độ phủ của F38 tăng rõ sau 20 phút điểm danh. Chạy với ``-s`` để in bảng cho quickstart.md. Chỉ bộ quy
tắc, không mô hình, không mạng; CAP ``Exercise`` nên mọi tin đi bộ nối giả lập. Mẫu ``DIEM_DANH`` được duyệt trong phạm vi
kiểm thử (đồ gá ``checkin_template``): câu chữ thật còn chờ Vai A.
"""

from __future__ import annotations

from collections import Counter
from datetime import timedelta

import pytest

from cuunan.checkin.models import AreaSpec
from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor
from cuunan.replay.scenario import list_scenarios, load_scenario, settings_for
from cuunan.service import CommandCenter
from tests.test_households_s1_replay import DATA, S1

CMD = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)
TRUC = Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)
OPEN_AT_H = 3  # mở đợt ở +3 giờ: nước đã lên, hàng rà soát đã dài (quickstart.md bước 4 của F38)
SEED = 2026


@pytest.mark.skipif(S1 not in list_scenarios(DATA), reason="chưa có S1")
def test_s1_checkin_raises_coverage(settings, checkin_template):
    scenario = load_scenario(DATA, S1)
    now = [scenario.base_time]
    s = settings_for(settings.model_copy(update={"data_dir": DATA, "scenario": S1}), scenario)
    center = CommandCenter(s, use_configured_client=False, clock=lambda: now[0])
    hh = center.households
    open_at = scenario.base_time + timedelta(hours=OPEN_AT_H)
    for m in scenario.messages:
        at = scenario.at(m)
        if at > open_at:
            break
        now[0] = at
        center.tick()
        center.ingest(m.text, m.channel, at, sender_kind=m.sender_kind, source_ref=m.msg_id)
        center.tick()
    now[0] = open_at
    center.tick()
    before = hh.coverage(open_at)
    queue_before = len(hh.review_queue(open_at))
    # Mỗi đợt thuộc một xã. Trên ảnh vệ tinh của S1, Hòa Thịnh (xã đông hộ nhất) không có hộ nào nằm trong nước, nên
    # đợt mở ở đó không đổi được độ phủ. Người chỉ huy khoanh xã có nhiều hộ trong nước nhất (F10 T035).
    homes = [h for h in hh.all_households() if h.lat is not None and h.lon is not None]
    wet = Counter(h.commune_code for h in homes if center.flood.zone_at(h.lat, h.lon) is not None)
    commune = wet.most_common(1)[0][0]
    lats, lons = zip(*((h.lat, h.lon) for h in homes if h.commune_code == commune), strict=True)
    west, east = min(lons) - 0.001, max(lons) + 0.001
    south, north = min(lats) - 0.001, max(lats) + 0.001
    box = [[west, south], [east, south], [east, north], [west, north], [west, south]]
    rid = center.checkin.draft(AreaSpec(kind="polygon", polygon=box), "mua_lu", 60, TRUC).round_id
    preview = center.checkin.preview(rid)
    center.checkin.approve(rid, CMD)
    center.checkin.pump()
    center.checkin.start_simulator(rid, TRUC, seed=SEED)
    keys = ("on", "can_giup", "da_so_tan", "tra_loi_khac", "chua_tra_loi")
    start = center.checkin.counts(rid)
    rows = [("0 phút (mở đợt)", before.label_vi, str(queue_before), *(str(start[k]) for k in keys))]
    for minute in range(1, 21):
        now[0] = open_at + timedelta(minutes=minute)
        center.tick()
        if minute in (5, 10, 20):
            cov = hh.coverage(now[0])
            c = center.checkin.counts(rid)
            rows.append(
                (
                    f"{minute} phút",
                    cov.label_vi,
                    str(len(hh.review_queue(now[0]))),
                    *(str(c[k]) for k in keys),
                )
            )
    after = hh.coverage(now[0])
    counts = center.checkin.counts(rid)
    print(f"\nT050 (S1, mở đợt ở +{OPEN_AT_H} giờ, hạt giống {SEED}, chỉ quy tắc, xã {commune})")
    print(
        f"Bản xem trước: {preview.in_area} hộ trong vùng, {len(preview.recipients)} nhận tin, "
        f"{len(preview.shared_contact)} dùng chung liên hệ, {len(preview.no_contact)} không có liên hệ, "
        f"{len(preview.open_incident)} đang có sự vụ mở, {len(preview.other_round)} trong đợt khác"
    )
    print(
        "| Sau khi mở đợt | Độ phủ | Hàng rà soát | Ổn | Cần giúp | Đã sơ tán | Trả lời khác | Chưa trả lời |"
    )
    print("|---|---|---|---|---|---|---|---|")
    for cells in rows:
        print("| " + " | ".join(cells) + " |")
    print("Số đếm sau 20 phút: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    print(f"SC-005: độ phủ {before.known}/{before.in_flood} → {after.known}/{after.in_flood}")
    assert after.known > before.known  # SC-005 [Mục tiêu]: độ phủ tăng sau 20 phút
    assert counts["chua_tra_loi"] > 0  # bộ giả lập có hộ im lặng: im lặng không bao giờ thành "an toàn"
