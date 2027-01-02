"""F01 US5 (T028–T030): kiểm thử thuộc tính cho máy trạng thái, không thêm phụ thuộc (research R-03).

Bộ sinh dùng ``random.Random(seed)``; hạt giống mặc định cố định, đổi được qua ``CUUNAN_PROPERTY_SEED``. Chuỗi số chẵn
bắt đầu ở ``RECEIVED``; chuỗi số lẻ bắt đầu ở một trạng thái ngẫu nhiên (như sự vụ nạp lại từ kho), để cả các trạng thái
nằm sâu như ``BLOCKED`` cũng được thử với đủ 7 dạng tác nhân. Mỗi chuỗi tối đa 30 bước. Mỗi bước chọn đích (khoảng 2/3 là đích hợp lệ theo bảng chuyển, còn lại bất kỳ trong
16 trạng thái), chọn một trong 7 dạng tác nhân, thỉnh thoảng thêm bằng chứng gọi lại rồi gọi ``transition()``.

Bộ kiểm ``_check_step`` độc lập với ``check_invariants()``: nó kiểm I1, I2, I6 theo định nghĩa trong hiến pháp, kiểm
mô hình không bao giờ chuyển được sự vụ, và đếm bản ghi nhật ký. Vì không gọi lại hàm được kiểm, nó phát hiện được lỗi
ở chính hàm đó (AC-F01-19).
"""

from __future__ import annotations

import os
import random
import time
from dataclasses import dataclass, field
from functools import cache

import pytest

from cuunan.domain import state_machine as sm
from cuunan.domain.enums import ActorKind, CallbackResult, EvidenceType, IncidentState, Role
from cuunan.domain.models import EvidenceItem, Incident, Location
from cuunan.domain.state_machine import ALLOWED, SYSTEM, Actor, TransitionError, transition
from cuunan.ledger import DecisionLedger
from tests.conftest import T0

S = IncidentState
DEFAULT_SEED = 20261212
WALKS, MAX_STEPS = 1_000, 30
VALID_SHARE = 2 / 3
CALLBACK_SHARE = 0.15
BLANK_REASON_SHARE = 0.1  # bước không ghi lý do: chuyển thu hồi lệnh giao đội phải từ chối

# 7 dạng tác nhân của AC-F01-18: người với từng vai trò trong 4 vai, người không vai, hệ thống, mô hình.
ACTOR_FORMS: dict[str, Actor] = {
    **{f"nguoi-{r.value}": Actor(ActorKind.HUMAN, f"nguoi-{r.value}", r) for r in Role},
    "nguoi-khong-vai": Actor(ActorKind.HUMAN, "nguoi-khong-vai"),
    "he-thong": SYSTEM,
    "mo-hinh": Actor(ActorKind.MODEL, "llm"),
}
FORM_NAMES = sorted(ACTOR_FORMS)
EVERY_TRANSITION = frozenset((a, b) for a, nexts in ALLOWED.items() for b in nexts)


def _seed() -> int:
    return int(os.environ.get("CUUNAN_PROPERTY_SEED", DEFAULT_SEED))


@dataclass
class WalkReport:
    seed: int
    trace: list[tuple[int, str, str, str, bool]] = field(
        default_factory=list
    )  # (chuỗi, từ, sang, tác nhân, được?)
    succeeded: set[tuple[IncidentState, IncidentState]] = field(default_factory=set)
    tried: set[tuple[IncidentState, IncidentState, str]] = field(default_factory=set)
    walks: int = 0
    steps: int = 0
    seconds: float = 0.0


class PropertyViolationError(AssertionError):
    pass


def _callback() -> EvidenceItem:
    return EvidenceItem(
        type=EvidenceType.GOI_LAI,
        detail="gọi lại",
        source="truc-xa",
        at=T0,
        callback_result=CallbackResult.XAC_NHAN,
    )


def _check_step(
    prev: IncidentState,
    to: IncidentState,
    actor: Actor,
    had_callback: bool,
    ok: bool,
    inc: Incident,
    ledger: DecisionLedger,
    expected_entries: int,
) -> str | None:
    """Kiểm một bước theo định nghĩa của hiến pháp; trả về mô tả vi phạm đầu tiên hoặc ``None``."""
    if len(ledger) != expected_entries:
        return f"nhật ký có {len(ledger)} bản ghi, số chuyển thành công là {expected_entries}"
    if not ok:
        return None if inc.state == prev else f"chuyển bị từ chối nhưng trạng thái đổi thành {inc.state}"
    if inc.state != to:
        return f"chuyển thành công nhưng sự vụ ở {inc.state}, không phải {to}"
    last = ledger.last()
    if last is None or last.action != f"STATE:{prev}->{to}" or last.actor_kind != actor.kind:
        return "bản ghi cuối không khớp chuyển vừa làm"
    if to not in ALLOWED[prev]:
        return f"chuyển ngoài bảng: {prev} → {to}"
    if actor.kind == ActorKind.MODEL:
        return "mô hình đã chuyển trạng thái sự vụ (FR-014)"
    if to == S.ASSIGNED and not (
        actor.kind == ActorKind.HUMAN and actor.role == Role.CHI_HUY and prev in (S.PROPOSED, S.ESCALATED)
    ):
        return "I1: vào ASSIGNED mà không phải người chỉ huy, hoặc không từ PROPOSED/ESCALATED"
    if (prev, to) == (S.ASSIGNED, S.TRIAGED) and not (
        actor.kind == ActorKind.HUMAN and actor.role == Role.CHI_HUY and last.payload["reason"].strip()
    ):
        return "I1: thu hồi lệnh giao đội mà không phải người chỉ huy, hoặc không có lý do"
    if to == S.CONFIRMED and not had_callback:
        return "I2: vào CONFIRMED khi chưa có gọi lại xác nhận thành công"
    if to == S.REJECTED and actor.kind != ActorKind.HUMAN:
        return "I6: vào REJECTED mà không phải con người"
    return None


def run_walks(seed: int, walks: int = WALKS, max_steps: int = MAX_STEPS) -> WalkReport:
    """Chạy ``walks`` chuỗi chuyển; ném ``PropertyViolationError`` (in hạt giống và chuỗi bước) ở vi phạm đầu tiên."""
    rng = random.Random(seed)
    report = WalkReport(seed)
    started = time.perf_counter()
    all_states = list(IncidentState)
    for walk in range(walks):
        start = S.RECEIVED if walk % 2 == 0 else rng.choice(all_states)
        inc = Incident(
            report_ids=["m1"], location=Location(), first_reported_at=T0, last_update_at=T0, state=start
        )
        ledger, successes, steps = DecisionLedger(), 0, []
        for _ in range(max_steps):
            prev = inc.state
            nexts = sorted(ALLOWED[prev], key=lambda s: s.value)
            if not nexts:
                break  # RESOLVED là trạng thái cuối
            to = rng.choice(nexts) if rng.random() < VALID_SHARE else rng.choice(all_states)
            form = rng.choice(FORM_NAMES)
            actor = ACTOR_FORMS[form]
            if rng.random() < CALLBACK_SHARE and not inc.has_successful_callback:
                inc.evidence = [*inc.evidence, _callback()]
            had_callback = inc.has_successful_callback
            reason = "" if rng.random() < BLANK_REASON_SHARE else "kiểm thử thuộc tính"
            try:
                transition(inc, to, actor=actor, ledger=ledger, reason=reason)
                ok = True
                successes += 1
            except (
                ValueError
            ):  # TransitionError, hoặc kho nhật ký từ chối bản ghi: sự vụ phải giữ nguyên (AC-F01-24)
                ok = False
            steps.append(f"  {prev} → {to} bởi {form}: {'được' if ok else 'từ chối'}")
            report.trace.append((walk, prev.value, to.value, form, ok))
            if to in ALLOWED[prev]:
                report.tried.add((prev, to, form))
            if ok:
                report.succeeded.add((prev, to))
            problem = _check_step(prev, to, actor, had_callback, ok, inc, ledger, successes)
            if problem is not None:
                raise PropertyViolationError(
                    f"vi phạm: {problem}\nhạt giống {seed} (đặt CUUNAN_PROPERTY_SEED={seed} để chạy lại), "
                    f"chuỗi số {walk}, các bước tới vi phạm đầu tiên:\n" + "\n".join(steps)
                )
        report.walks += 1
        report.steps += len(steps)
    report.seconds = time.perf_counter() - started
    return report


@cache
def _report(seed: int) -> WalkReport:
    return run_walks(seed)


def test_random_walks_keep_invariants():
    """AC-F01-04: 1.000 chuỗi ngẫu nhiên không vi phạm I1, I2, I6; số bản ghi đúng bằng số chuyển thành công."""
    report = _report(_seed())
    assert report.walks == WALKS
    assert report.steps == len(report.trace) > WALKS * 5


def test_random_walks_cover_all_transitions():
    """AC-F01-18: mỗi chuyển hợp lệ thành công ít nhất một lần; mỗi chuyển được thử với đủ 7 dạng tác nhân."""
    report = _report(_seed())
    assert EVERY_TRANSITION - report.succeeded == set()
    missing = {(a, b, f) for a, b in EVERY_TRANSITION for f in FORM_NAMES} - report.tried
    assert missing == set(), sorted(missing, key=str)[:10]


def test_random_walks_are_reproducible():
    """AC-F01-20: cùng hạt giống cho cùng chuỗi và cùng kết quả; 1.000 chuỗi xong trong 10 giây [Mục tiêu]."""
    first = _report(_seed())
    again = run_walks(_seed())
    assert again.trace == first.trace
    assert max(first.seconds, again.seconds) <= 10.0


def test_property_check_detects_a_recall_without_its_guards(monkeypatch):
    """F01 T058: gỡ riêng phần kiểm vai, hoặc riêng phần kiểm lý do, của chuyển thu hồi thì bộ kiểm độc lập báo hỏng."""
    original = sm.check_invariants

    def without_role(incident: Incident, to: IncidentState, actor: Actor) -> None:
        if (incident.state, to) != (S.ASSIGNED, S.TRIAGED):
            original(incident, to, actor)

    with monkeypatch.context() as m:
        m.setattr(sm, "check_invariants", without_role)
        with pytest.raises(PropertyViolationError, match=r"(?s)(thu hồi|mô hình).*ASSIGNED → TRIAGED bởi"):
            run_walks(_seed())
    monkeypatch.setattr(sm, "strip_invisible", lambda _reason: "có lý do")
    with pytest.raises(PropertyViolationError, match=r"(?s)^vi phạm: I1: thu hồi.*ASSIGNED → TRIAGED bởi"):
        run_walks(_seed())


def test_property_check_detects_removed_guard(monkeypatch):
    """AC-F01-19: gỡ tạm mọi kiểm tra tác nhân của chuyển vào ASSIGNED (I1 và dòng ASSIGNED của bảng tác nhân) thì
    bộ kiểm độc lập báo hỏng, in hạt giống và chuỗi bước."""
    original = sm.check_invariants

    def without_i1(incident: Incident, to: IncidentState, actor: Actor) -> None:
        if to == S.ASSIGNED:
            if to not in ALLOWED[incident.state]:
                raise TransitionError(f"không được chuyển {incident.state} → {to}")
            return
        original(incident, to, actor)

    monkeypatch.setattr(sm, "check_invariants", without_i1)
    with pytest.raises(
        PropertyViolationError, match=r"(?s)^vi phạm: I1.*hạt giống \d+.*chuỗi số \d+.* → ASSIGNED bởi"
    ):
        run_walks(_seed())
