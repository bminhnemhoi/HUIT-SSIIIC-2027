"""F32 T049: SC-003 ("Cần giúp" vào hàng đợi, phân vị 95 ≤ 5 giây) và SC-006 (bản xem trước 2.000 hộ ≤ 1 giây).

Cả hai ngưỡng là [Mục tiêu]. Chạy ``-s`` để in số đo, ghi vào research.md kèm mã commit và máy đo.
"""

from __future__ import annotations

import statistics
import time

from cuunan.checkin.models import AreaSpec

from cuunan.domain.enums import Channel
from tests.test_checkin_rounds import CMD, SQUARE, TRUC_ACTOR, homes


def test_checkin_latency_and_preview(center, checkin_template):
    center.households.load(homes(2000))
    rid = center.checkin.draft(AreaSpec(kind="polygon", polygon=SQUARE), "mua_lu", 60, TRUC_ACTOR).round_id
    t = time.perf_counter()
    preview = center.checkin.preview(rid)
    preview_s = time.perf_counter() - t
    assert preview.in_area == 2000
    assert preview_s <= 1.0
    center.checkin.approve(rid, CMD)
    center.checkin.pump()
    took = []
    for i in range(40):
        t = time.perf_counter()
        res = center.receive("2", Channel.SMS, contact_ref=f"ref-h{i:04d}")
        took.append(time.perf_counter() - t)
        assert res["kind"] == "intake"
    p95 = statistics.quantiles(took, n=20)[-1]
    assert p95 <= 5.0
    print(
        f"\nSC-006: bản xem trước 2000 hộ {preview_s * 1000:.0f} ms; "
        f"SC-003: 'Cần giúp' vào hàng đợi p95 {p95 * 1000:.0f} ms, trung vị {statistics.median(took) * 1000:.0f} ms "
        f"(40 câu, chỉ quy tắc)"
    )
