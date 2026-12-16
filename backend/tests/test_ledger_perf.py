"""F02 T011: đo thời gian ghi nhật ký (AC-F02-04). Ngưỡng 5 ms trung vị là [Mục tiêu]; số đo in ra để ghi vào quickstart."""

import statistics
import time

import pytest

from cuunan.domain.enums import ActorKind
from cuunan.ledger import DecisionLedger

N = 1000


@pytest.mark.perf
@pytest.mark.parametrize("store", ["ledger.jsonl", "ledger.sqlite3"])
def test_append_median_under_5ms(tmp_path, store, capsys):
    ledger = DecisionLedger(tmp_path / store)
    times: list[float] = []
    for k in range(N):
        start = time.perf_counter()
        ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="do-thoi-gian",
            action="TEST:GHI",
            incident_id=f"inc_{k % 50}",
            payload={"k": k, "reason": "nước lên tới mái ở thôn Mỹ Xuân"},
        )
        times.append(time.perf_counter() - start)
    ledger.close()
    times.sort()
    median, p95 = statistics.median(times) * 1000, times[int(N * 0.95)] * 1000
    with capsys.disabled():
        print(f"\n[F02 T011] {store}: {N} lần ghi, trung vị {median:.3f} ms, p95 {p95:.3f} ms")
    assert median <= 5.0, f"trung vị {median:.3f} ms vượt mốc 5 ms [Mục tiêu]"
    assert len(DecisionLedger(tmp_path / store)) == N
