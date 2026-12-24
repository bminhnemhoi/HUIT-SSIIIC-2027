"""F35 T060 và phần T071 rút gọn: báo cáo của một buổi chạy thật qua trình phát lại, và những gì báo cáo không được có."""

from __future__ import annotations

import json
import re

from cuunan.domain.enums import Channel, Priority
from cuunan.drills.ownership import read_rows
from cuunan.drills.report import (
    HEADER_VI,
    RUNNING_VI,
    Drill,
    build_report,
    to_json,
    to_markdown,
)
from cuunan.replay.runner import ReplayRunner
from tests.drills.test_scoring import hand_drill, hand_rows
from tests.test_center_flow import FLAG_B
from tests.test_human_review import PHU_HIEP
from tests.test_replay_control import CHI_HUY, scenario


def _cut(sent: int, *, stopped: bool = True):
    """Buổi mẫu 60 tin bị dừng ngay sau tin thứ ``sent``."""
    rows = hand_rows()
    end = next(i for i, r in enumerate(rows) if r.payload.get("source_ref") == f"D60-{sent + 1:02d}")
    kept = rows[:end]
    if stopped:
        last = kept[-1]
        start = rows[0]
        kept.append(
            type(last)(
                last.seq + 1,
                last.at,
                "human",
                start.actor_id,
                "REPLAY:DUNG",
                None,
                {"sent": sent, "total": 60},
            )
        )
    return kept


def test_incomplete_session_report():
    sent = 30
    report = build_report(_cut(sent), hand_drill(sent=sent))
    assert report["header_vi"] == HEADER_VI
    assert report["complete"] is False
    sentence = "Buổi chưa hoàn tất: dừng ở giờ kịch bản 18:29 ngày 19/11/2025; không dùng để so trước và sau."
    assert report["notices_vi"][0] == sentence
    text = to_markdown(report)
    assert text.index("DIỄN TẬP") < text.index(HEADER_VI) < text.index(sentence) < text.index("## ")
    assert report["playback"]["messages_sent"] == 30
    # Chỉ chấm trên các tin đã phát: 20 hộ nhóm A, 5 hộ nhóm B
    assert len(report["cases"]) == 25
    assert report["under_triage"]["label_p1"] == 20


def test_a_session_still_playing_says_so_and_is_not_complete():
    report = build_report(_cut(30, stopped=False), hand_drill(sent=30, running=True))
    assert (report["complete"], report["running"], report["notices_vi"][0]) == (False, True, RUNNING_VI)
    assert report["playback"]["stopped_at"] is None


def test_a_session_ended_by_a_message_limit_is_incomplete():
    """Phát có giới hạn số tin thì hết lượt mà không có ``REPLAY:DUNG``: vẫn là buổi chưa hoàn tất."""
    report = build_report(_cut(30, stopped=False), hand_drill(sent=30))
    assert report["complete"] is False
    assert "18:29 ngày 19/11/2025" in report["notices_vi"][0]


def test_only_the_latest_session_is_scored():
    rows = hand_rows()
    again = [type(r)(r.seq + len(rows), r.at, *(getattr(r, f) for f in r.__slots__[2:])) for r in rows]
    twice = build_report([*rows, *again], hand_drill())
    assert twice["corrections"] == build_report(rows, hand_drill())["corrections"]


def test_late_messages_and_messages_outside_the_scenario_are_warned_about():
    labels = {k: v for k, v in hand_drill().labels.items() if k != "D60-60"}
    report = build_report(hand_rows(), hand_drill(late_count=3, max_lag_s=2.25, labels=labels))
    assert report["warnings_vi"][0].startswith("3 tin vào trễ so với lịch, trễ nhất 2,2 giây thật")
    assert report["warnings_vi"][-1] == "Tin kịch bản không có nhãn, không chấm: D60-60."
    assert report["tto"]["scenario_seconds"]["other_level"]["unowned"] == 1


def test_report_of_real_commands_holds_no_text_name_phone_place_or_person(
    center, data_dir, operator, commander
):
    """Đối chiếu với chính các giá trị đã nhập: không thứ nào xuất hiện ở hai bản của báo cáo."""
    runner = ReplayRunner(center)
    sc = scenario(data_dir, [0, 60])
    runner.start(sc, speed=6000, requested_by=CHI_HUY)
    runner.wait()
    a = center.ingest(PHU_HIEP, Channel.ZALO, phone="0900000331")
    b = center.ingest(FLAG_B, Channel.ZALO, phone="0900000331")
    reason = "chị Ví Dụ ở nhà số 7 báo qua số 0900000331"
    center.merge_incidents(b.incident_id, a.incident_id, reason, operator)
    center.set_priority(b.incident_id, Priority.P2, reason, operator)
    center.set_location(b.incident_id, 12.98765, 109.12345, operator)
    plan = center.propose_dispatch(commander)
    assert plan["assignments"]

    before = [e.model_dump_json() for e in center.ledger]
    drill = Drill(
        sc.scenario_id,
        sc.base_time,
        [(m.msg_id, sc.at(m)) for m in sc.messages],
        sc.labels,
        {k: v.level for k, v in runner.arrivals.items()},
        sent=runner.status.sent,
    )
    report = build_report(read_rows(center.ledger), drill)
    assert [e.model_dump_json() for e in center.ledger] == before

    kept = next(x for x in report["cases"] if x["incident_id"] == b.incident_id)
    assert (kept["messages"], kept["messages_outside_scenario"]) == ([], 2)
    assert kept["owner"]["by"] == "trực ban xã"
    assert {"gộp tay một sự vụ khác vào", "đặt vị trí"} <= {t["text_vi"] for t in kept["timeline"]}
    assert a.incident_id != b.incident_id
    for text in (to_json(report), to_markdown(report)):
        for secret in ("Ví Dụ", "0900000331", "12.98", "109.12", operator.actor_id, commander.actor_id):
            assert secret not in text
        for message in (PHU_HIEP, FLAG_B, *(m.text for m in sc.messages)):
            for piece in re.findall(r"\S+(?: \S+){3}", message):  # mọi cụm bốn chữ của tin
                assert piece not in text
        assert not re.search(r"\d{1,3}\.\d{5,}", text)
    forbidden = {"actor_id", "reason", "text", "note", "lat", "lon", "rank", "phone", "per_trainee"}

    def keys(x):
        if isinstance(x, dict):
            for k, v in x.items():
                yield k
                yield from keys(v)
        elif isinstance(x, list):
            for v in x:
                yield from keys(v)

    assert not forbidden & set(keys(json.loads(to_json(report))))
