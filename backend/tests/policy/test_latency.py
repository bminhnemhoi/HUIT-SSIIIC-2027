"""F18 T009 (AC-F18-04, SC-003): 1.000 lần đánh giá trộn mọi loại hành động với bộ luật đầy đủ, trung vị ≤ 5 ms.

Ngưỡng 5 ms là [Mục tiêu]; số trung vị in ra để ghi [Đã đo] vào SC-003. Đo ``check()`` không có nhật ký (bản ghi
POLICY:* là phần của F02, đã đo riêng ở test_ledger_perf.py).
"""

from __future__ import annotations

import statistics
import time

from cuunan.policy.engine import PolicyEngine
from tests.policy.test_rule_coverage import CASES

RUNS = 1_000
TARGET_MS = 5.0


def test_policy_latency_median_under_5ms():
    actions = [action for cases in CASES.values() for _, action, _ in cases]
    assert len({a.action for a in actions}) >= 7  # đủ mọi loại hành động
    engine = PolicyEngine()
    samples = []
    for i in range(RUNS):
        action = actions[i % len(actions)]
        start = time.perf_counter()
        engine.check(action)
        samples.append((time.perf_counter() - start) * 1000)
    median = statistics.median(samples)
    print(
        f"\nđộ trễ cổng chính sách: trung vị {median:.4f} ms, p95 {statistics.quantiles(samples, n=20)[-1]:.4f} ms"
    )
    assert median <= TARGET_MS
