"""F35 T125 (SC-002): buổi 60 tin có báo cáo trong 60 giây; buổi 2.000 tin thì chỉ đo, không đặt ngưỡng.

Buổi 2.000 tin là buổi mẫu 60 tin lặp lại với mã mới. Đo tay, từ thư mục ``backend``:

    uv run python -m tests.drills.test_scoring_perf
"""

from __future__ import annotations

import time
from dataclasses import replace
from datetime import timedelta

from cuunan.drills.ownership import Row
from cuunan.drills.report import Drill, build_report, to_json, to_markdown
from tests.drills.test_scoring import hand_drill, hand_rows

ID_KEYS = (
    "msg_id",
    "source_ref",
    "report_id",
    "new_incident_id",
    "absorbed_incident_id",
    "other_incident_id",
)


def large_drill(messages: int) -> tuple[list[Row], Drill]:
    """Buổi mẫu lặp lại cho đủ ``messages`` tin; mỗi lần lặp mang mã sự vụ, mã tin và mã hộ riêng."""
    base, one = hand_drill(), hand_rows()
    start, body = one[0], one[1:]
    span = timedelta(hours=2)
    rows, schedule, labels, arrivals = [start], [], {}, {}
    for k in range(-(-messages // len(base.schedule))):
        left = messages - k * len(base.schedule)
        keep = {ref for ref, _ in base.schedule[:left]}
        tag = f"@{k}"
        for r in body:
            if r.action == "MSG:RECEIVED" and r.payload["source_ref"] not in keep:
                break
            p = {a: f"{b}{tag}" if a in ID_KEYS else b for a, b in r.payload.items()}
            if "moved_report_ids" in p:
                p["moved_report_ids"] = [m + tag for m in p["moved_report_ids"]]
            iid = r.incident_id and r.incident_id + tag
            rows.append(replace(r, seq=len(rows), at=r.at + span * k, incident_id=iid, payload=p))
        schedule += [(ref + tag, at + span * k) for ref, at in base.schedule if ref in keep]
        arrivals |= {ref + tag: v for ref, v in base.arrivals.items()}
        for ref, lb in base.labels.items():
            ids = {a: f"{lb[a]}{tag}" for a in ("household_id", "incident_id")}
            labels[ref + tag] = {**lb, **ids}
    return rows, replace(base, schedule=schedule, labels=labels, arrivals=arrivals)


def timed(messages: int) -> tuple[float, dict]:
    rows, drill = large_drill(messages)
    t0 = time.perf_counter()
    report = build_report(rows, drill)
    to_json(report)
    to_markdown(report)
    return time.perf_counter() - t0, report


def test_report_60_events_under_60s():
    seconds, report = timed(60)
    assert len(report["cases"]) == 49
    assert seconds < 60


def test_a_larger_drill_scales_every_count():
    """Buổi lặp 3 lần thì mọi số đếm gấp 3: số đo buổi lớn chạy trên đúng phép chấm, không phải trên dữ liệu bị loại."""
    small, large = timed(60)[1], timed(180)[1]
    assert len(large["cases"]) == 3 * len(small["cases"])
    for part, key in (("merge_errors", "wrong"), ("merge_errors", "missed")):
        assert large[part][key]["n"] == 3 * small[part][key]["n"]
    assert large["corrections"]["total"] == 3 * small["corrections"]["total"]
    assert large["under_triage"]["after_person"] == 3 * small["under_triage"]["after_person"]


if __name__ == "__main__":
    for size in (60, 2000):
        runs = sorted(timed(size)[0] for _ in range(3))
        rows, _ = large_drill(size)
        print(
            f"{size} tin, {len(rows)} bản ghi: {runs[1]:.2f} giây (giữa của 3 lần, {runs[0]:.2f}-{runs[2]:.2f})"
        )
