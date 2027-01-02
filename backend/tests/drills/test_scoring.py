"""F35 T053–T057, T061: chấm một buổi mẫu 60 tin và so với đáp án tính tay (``fixtures/hand_ledger_60``).

Nhật ký mẫu dựng tay, nên ``test_hand_ledger_has_the_shape_of_a_real_one`` giữ nó đúng dạng: mọi hành động và mọi khóa
nó dùng phải có trong nhật ký do lệnh thật ghi ra.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from cuunan.domain.enums import CallbackResult, Channel, Priority
from cuunan.drills import ownership, report
from cuunan.drills.ownership import PRIORITIES, read_rows
from cuunan.drills.report import Drill, build_report, to_json, to_markdown
from cuunan.replay.runner import ReplayRunner
from cuunan.service import PlanDecision, ReviewDecision
from tests.test_center_flow import FLAG_A, FLAG_B, MSG_A, RESHARE
from tests.test_human_review import PHU_HIEP
from tests.test_replay_control import CHI_HUY, scenario

HAND = Path(__file__).parent / "fixtures" / "hand_ledger_60"


def hand_rows():
    return read_rows(
        json.loads(line) for line in (HAND / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
    )


def hand_drill(**changes) -> Drill:
    d = json.loads((HAND / "drill.json").read_text(encoding="utf-8"))
    base = datetime.fromisoformat(d["base_time"])
    values = {
        "scenario_id": d["scenario_id"],
        "base_time": base,
        "schedule": [(ref, base + timedelta(seconds=t)) for ref, t in d["schedule"]],
        "labels": {x["msg_id"]: x for x in d["labels"]},
        "arrivals": d["arrivals"],
    }
    return Drill(**{**values, **changes})


@pytest.fixture(scope="module")
def expected():
    return json.loads((HAND / "expected.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def scored():
    return build_report(hand_rows(), hand_drill())


def test_score_matches_hand_answers(scored, expected):
    assert scored["playback"]["messages_sent"] == scored["playback"]["messages_total"] == 60
    assert scored["complete"] is True
    fixed = scored["corrections"]
    assert {k: fixed[k] for k in expected["corrections"]} == expected["corrections"]
    rows = [
        {
            "messages": c["messages"],
            "label_level": c["label_level"],
            "final_level": c["final_level"],
            "final_state": c["final_state"],
            "owner": c["owner"] and c["owner"]["kind"],
            "tto_scenario_s": c["tto_scenario_s"],
            "tto_operator_s": c["tto_operator_s"],
            "not_computable": c["tto_not_computable_vi"] is not None,
            "under": c["under_triage"]
            and [c["under_triage"]["system_under"], c["under_triage"]["person_under"]],
        }
        for c in scored["cases"]
    ]
    for got, want in zip(rows, sorted(expected["cases"], key=lambda c: c["messages"]), strict=True):
        assert got == want


def test_tto_uses_f24_function(expected, monkeypatch):
    """Một định nghĩa duy nhất: báo cáo gọi đúng hàm mà ``eval/tto.py`` gọi, không tự tính lại."""
    calls = []
    real = ownership.time_to_ownership
    monkeypatch.setattr(report, "time_to_ownership", lambda *a, **kw: calls.append(kw) or real(*a, **kw))
    out = build_report(hand_rows(), hand_drill())["tto"]
    assert len(calls) == 2
    for unit in ("scenario_seconds", "operator_seconds"):
        assert {p: out[unit]["by_priority"][p] for p in PRIORITIES} == expected["tto"][unit]
        assert out[unit]["first_owner_by"] == expected["first_owner_by"]
    assert (out["scenario_seconds"]["n"], out["scenario_seconds"]["unowned"]) == (25, 23)


def test_under_triage_two_columns(scored, expected):
    assert scored["under_triage"] == expected["under_triage"]
    by_message = {c["under_triage"]["message"]: c for c in scored["cases"] if c["under_triage"]}
    lowered = by_message["D60-01"]
    assert lowered["label_level"] == "P1"
    assert lowered["owner"]["by"] == "trực ban xã"
    assert (lowered["under_triage"]["system_level"], lowered["under_triage"]["person_level"]) == ("P1", "P2")
    left = by_message["D60-20"]["under_triage"]
    assert (left["no_owner"], left["person_level"]) == (True, "P3")


def test_under_triage_without_arrival_snapshots_is_not_computable(expected):
    """Máy chủ khởi động lại thì mất ảnh chụp mức lúc tin đến: cột hệ thống nói không tính được, cột người còn nguyên."""
    under = build_report(hand_rows(), hand_drill(arrivals={}))["under_triage"]
    assert (under["system_on_arrival"], under["system_not_computable"]) == (0, 20)
    assert under["after_person"] == expected["under_triage"]["after_person"]


def test_a_p1_message_after_the_owner_is_judged_on_the_final_level():
    """Tin nhãn P1 tới sau khi đã có người nhận: không trách quyết định trước đó, xét mức ở cuối buổi."""
    d = hand_drill()
    labels = {**d.labels, "D60-22": {**d.labels["D60-22"], "urgency": "P1"}}
    rows = (
        hand_rows()
    )  # hộ 1 của nhóm B: tin 22 vào lúc giây 1.260, đúng lúc duyệt; dời lần duyệt lên trước tin đó
    owner = next(i for i, r in enumerate(rows) if r.action == "STATE:PROPOSED->ASSIGNED")
    first_after = next(i for i, r in enumerate(rows) if r.payload.get("msg_id") == "msg-22")
    rows.insert(first_after, rows.pop(owner))
    rows = [replace(r, seq=i) for i, r in enumerate(rows)]
    raised = next(i for i, r in enumerate(rows) if i > first_after and r.action == "TRIAGE")
    rows[raised] = replace(rows[raised], payload={**rows[raised].payload, "category": "P1"})
    out = build_report(rows, hand_drill(labels=labels))
    (case,) = [c for c in out["cases"] if "D60-22" in c["messages"]]
    assert case["label_level"] == "P1"  # mức cao nhất trong các tin của sự vụ
    assert case["under_triage"]["p1_message_after_owner"] is True
    assert (case["under_triage"]["person_level"], case["under_triage"]["person_under"]) == ("P1", False)


def test_merge_errors_by_household(scored, expected):
    wrong, missed = scored["merge_errors"]["wrong"], scored["merge_errors"]["missed"]
    assert [[p["messages"], p["by"]] for p in wrong["pairs"]] == expected["wrong_merges"]
    assert [[p["messages"], p["by"], p["flagged"]] for p in missed["pairs"]] == expected["missed_merges"]
    assert (wrong["n"], wrong["by_system"], wrong["by_person"]) == (4, 2, 2)
    assert (missed["n"], missed["by_system"], missed["by_person"], missed["flagged"]) == (3, 2, 1, 1)


def test_timeline_follows_a_case_through_merges_and_splits(scored):
    """Sự vụ bị gộp tay vẫn nằm trong dòng thời gian của sự vụ giữ lại, kể cả khi gộp, tách rồi gộp lần nữa."""
    (case,) = [c for c in scored["cases"] if c["messages"] == ["D60-48", "D60-49"]]
    actions = [t["action"] for t in case["timeline"]]
    assert [a for a in actions if a in {"MSG:RECEIVED", "MANUAL_MERGE", "SPLIT"}] == [
        "MSG:RECEIVED",
        "MSG:RECEIVED",
        "MANUAL_MERGE",
        "SPLIT",
        "MANUAL_MERGE",
    ]
    assert actions.count("STATE:REVIEW->REJECTED") == 2  # hai sự vụ bị gộp vào được đóng
    seqs = [t["seq"] for t in case["timeline"]]
    assert seqs == sorted(set(seqs))


def test_messages_without_a_household_are_compared_by_gold_incident(expected):
    d = hand_drill()
    shared = {
        ref: {**d.labels[ref], "household_id": None, "incident_id": "G-X"} for ref in ("D60-57", "D60-58")
    }
    missed = build_report(hand_rows(), hand_drill(labels={**d.labels, **shared}))["merge_errors"]["missed"]
    assert [p["messages"] for p in missed["pairs"]] == [
        *(m for m, _, _ in expected["missed_merges"]),
        ["D60-57", "D60-58"],
    ]


def test_score_pure_and_deterministic(scored):
    again = build_report(hand_rows(), hand_drill())
    assert to_json(again).encode() == to_json(scored).encode()
    assert to_markdown(again).encode() == to_markdown(scored).encode()
    # Nạp mô-đun chấm không kéo theo trích xuất, khách mô hình, kho hay bộ điều phối
    code = (
        "import sys, cuunan.drills.report; print(*sorted(m for m in sys.modules if m.startswith('cuunan')))"
    )
    loaded = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout
    assert loaded.split() == [
        "cuunan",
        "cuunan.drills",
        "cuunan.drills.corrections",
        "cuunan.drills.ownership",
        "cuunan.drills.report",
    ]
    source = Path(report.__file__).read_text(encoding="utf-8") + Path(ownership.__file__).read_text(
        encoding="utf-8"
    )
    assert not re.search(r"\b(now|utcnow|today|monotonic|perf_counter)\(|\bopen\(|read_text\(|socket", source)


def test_hand_ledger_has_the_shape_of_a_real_one(center, clock, operator, commander, team_lead, data_dir):
    """Không để lặp lại lỗi của F24: nhật ký dựng tay không được dùng hành động hay khóa mà sản phẩm không ghi."""
    center.ingest(MSG_A, Channel.ZALO, source_ref="M-1")
    center.ingest(MSG_A.replace("tới mái", "lên mái"), Channel.ZALO, source_ref="M-2")
    b = center.ingest(PHU_HIEP, Channel.ZALO)
    plan = center.propose_dispatch(commander)
    done = b.incident_id  # chỉ rõ sự vụ: thứ tự lệnh theo mã sự vụ, mà mã là ngẫu nhiên
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[done]), commander)
    center.team_update(center.incident(done).assigned_team_id, done, "nhan", team_lead)
    center.fields.edit(b.incident_id, operator, "gọi lại: 5 người", people_count=5)
    c = center.ingest(RESHARE, Channel.ZALO)
    center.record_callback(c.incident_id, CallbackResult.SAI_THONG_TIN, "gọi lại: tin sai", operator)
    center.review(c.incident_id, ReviewDecision(action="bac_bo", reason="gọi lại: không có ai kẹt"), operator)
    d = center.ingest(FLAG_A, Channel.ZALO, phone="0900000331")
    e = center.ingest(FLAG_B, Channel.ZALO, phone="0900000331")
    center.merge_incidents(e.incident_id, d.incident_id, "gọi lại: cùng một hộ", operator)
    center.split_report(e.incident_id, d.msg_id, "gọi lại: hai hộ khác nhau", operator)
    center.set_priority(e.incident_id, Priority.P2, "gọi lại: đã an toàn hơn", operator)
    real: dict[str, set[str]] = {}
    for entry in center.ledger:
        real.setdefault(entry.action, set()).update(entry.payload)

    # Phần điều khiển phát lại và lần duyệt một sự vụ chờ người: hai buổi nhỏ khác, cùng cổng ghi
    other = center.__class__(center.settings, use_configured_client=False, clock=clock)
    runner = ReplayRunner(other)
    runner.start(scenario(data_dir, [0, 86_400]), speed=60, requested_by=CHI_HUY)
    runner.pause(CHI_HUY)
    runner.resume(CHI_HUY)
    runner.stop(CHI_HUY)
    f = other.store.incidents
    for iid in list(f):
        other.record_callback(iid, CallbackResult.SAI_THONG_TIN, "nghe không rõ", operator)
        other.review(
            iid, ReviewDecision(action="giu_muc", reason="gọi lại: đúng", priority=Priority.P1), operator
        )
    for entry in other.ledger:
        real.setdefault(entry.action, set()).update(entry.payload)

    for r in hand_rows():
        assert r.action in real, r.action
        assert set(r.payload) <= real[r.action], r.action
