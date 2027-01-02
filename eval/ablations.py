"""Thí nghiệm cắt bỏ chạy trong tiến trình đánh giá (F24 T044, AC-F24-23; ``eval/PROTOCOL.md`` mục 5).

Sản phẩm không có cờ "cắt bỏ": mỗi biến thể thay đúng một hàm trong phạm vi một khối ``with`` rồi trả lại nguyên
(research R14). Cấu hình lấy bản sao, nhật ký và bộ đệm để ở thư mục tạm, nên chạy xong không có gì trong sản phẩm đổi.
"""

from __future__ import annotations

import tempfile
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager, nullcontext
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest.mock import patch

from cuunan.config import EPHEMERAL_STATE, LlmProvider, get_settings
from cuunan.dispatch import solver
from cuunan.domain.models import Assignment, Incident, Team
from cuunan.replay.evaluate import message_rows
from cuunan.replay.runner import ReplayRunner
from cuunan.replay.scenario import Scenario, settings_for
from cuunan.service import center as center_module
from cuunan.service.center import CommandCenter


@contextmanager
def without_credibility() -> Iterator[None]:
    """Bỏ điểm tin cậy: mọi sự vụ được tin như nhau (C = 1), bằng chứng không còn kéo mức xuống hay chuyển người."""
    with patch.object(center_module, "credibility", lambda inc: (1.0, {})):
        yield


def nearest_team_with_room(
    jobs: list[Incident],
    teams: list[Team],
    reach: dict[str, set[str]],
    travel: Any = None,
    single: frozenset[str] = frozenset(),
) -> list[Assignment]:
    """Cách làm tay: lấy lần lượt từng sự vụ theo mức, giao cho đội gần nhất còn chỗ, không nhìn các sự vụ sau."""
    travel = travel or solver._travel()
    at = {t.team_id: (t.lat, t.lon) for t in teams}
    free_at = dict.fromkeys(at, 0.0)
    load, tasks = dict.fromkeys(at, 0), dict.fromkeys(at, 0)
    out: list[Assignment] = []
    for inc in sorted(jobs, key=lambda i: (solver._tier(i), -solver._priority(i))):
        people = inc.people_count or 1
        options = [
            t
            for t in teams
            if t.team_id in reach.get(inc.incident_id, set())
            and tasks[t.team_id] < (1 if t.team_id in single else solver.MAX_TASKS)
            and (tasks[t.team_id] == 0 or load[t.team_id] + people <= t.capacity)
        ]
        if not options:
            continue
        dest = (inc.location.lat or 0.0, inc.location.lon or 0.0)
        best = min(options, key=lambda t: (travel.seconds(at[t.team_id], dest, t.mode), t.team_id))
        tid = best.team_id
        arrive = free_at[tid] + travel.seconds(at[tid], dest, best.mode)
        out.append(solver._order(inc, best, arrive / 60.0))
        at[tid], free_at[tid] = dest, arrive + solver.SERVICE_S
        load[tid], tasks[tid] = load[tid] + people, tasks[tid] + 1
    return out


@contextmanager
def nearest_team() -> Iterator[None]:
    """Thay bộ giải định tuyến bằng "đội gần nhất còn chỗ"; tầm với và sức chứa giữ nguyên."""

    def orders(p: solver._Problem, _start: Any) -> list[Assignment]:
        return nearest_team_with_room(p.jobs, p.teams, p.screened.reach, p.travel, p.single)

    with patch.object(solver, "_main_orders", orders):  # cả phương án khởi đầu lẫn bước sửa theo giờ tới nơi
        yield


@dataclass(frozen=True, slots=True)
class Variant:
    key: str
    label_vi: str
    change: Callable[[], AbstractContextManager[None]] = nullcontext
    compares: str = "muc"  # "muc": chỉ số của metrics.py; "dieu-dong": chỉ số của phương án điều động
    reason: str | None = None  # có lý do thì không chạy, bảng in lý do


VARIANTS: tuple[Variant, ...] = (
    Variant("bo-diem-tin-cay", "Bỏ điểm tin cậy", without_credibility),
    Variant("doi-gan-nhat", "Đội gần nhất còn chỗ thay bộ giải", nearest_team, compares="dieu-dong"),
    Variant(
        "chi-mo-hinh-nho",
        "Chỉ mô hình nhỏ, không chuyển ca khó lên mô hình lớn",
        reason="chưa chạy: cấu hình lai cần mô hình đám mây, chờ Vai A duyệt ngân sách",
    ),
)


@dataclass(frozen=True, slots=True)
class Outcome:
    rows: list[dict[str, Any]]
    dispatch: dict[str, dict[str, Any]]  # theo mã tin đầu của sự vụ: mức và phút tới nơi


def run_variant(
    scenario: Scenario,
    change: Callable[[], AbstractContextManager[None]] = nullcontext,
    provider: str = "none",
) -> Outcome:
    """Phát lại kịch bản với một thay đổi. ``nullcontext`` là cấu hình đầy đủ."""
    with tempfile.TemporaryDirectory() as tmp, change():
        settings = settings_for(get_settings(), scenario).model_copy(
            update={
                "llm_provider": LlmProvider(provider),
                "cloud_llm_synthetic_only": True,
                "llm_cache_path": Path(tmp) / "llm_cache.json",
                "state_dir": Path(tmp) / "state",
                **EPHEMERAL_STATE,
            }
        )
        center = CommandCenter(settings, use_configured_client=provider != "none")
        runner = ReplayRunner(center)
        status = runner.run_sync(scenario, None)
        if status.errors:
            # Chỉ mã tin và loại lỗi: câu ngoại lệ có thể chép chữ của tin
            kinds = [": ".join(e.split(": ", 2)[:2]) for e in status.errors[:3]]
            raise RuntimeError(f"lượt phát lại có {len(status.errors)} tin lỗi ({'; '.join(kinds)})")
        rows = message_rows(center, scenario, runner.arrivals)
        return Outcome(rows, _dispatch(center, rows))


def _dispatch(center: CommandCenter, rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Phương án đề xuất sau tin cuối: mỗi sự vụ đang chờ đội có được giao không, sau bao nhiêu phút."""
    first = {r["system_cluster"] for r in rows}
    ref = {m.msg_id: m.source_ref for m in center.store.messages.values() if m.source_ref in first}
    name = {center.store.msg_to_incident[mid]: sid for mid, sid in ref.items()}
    plan = center.store.plans[center.propose_dispatch()["plan_id"]]
    eta = {a.incident_id: a.eta_minutes for a in plan.assignments}
    out: dict[str, dict[str, Any]] = {}
    # Sự vụ chờ người xem lại mà phương án giữ sẵn đội cũng đang chưa có đội: bỏ sót nó thì hai phương án lệch tập sự vụ.
    for iid in [*eta, *plan.unassigned, *plan.held_for_review]:
        triage = center.store.incidents[iid].triage
        if iid in name and triage is not None:
            out[str(name[iid])] = {"level": triage.category.value, "eta_minutes": eta.get(iid)}
    return dict(sorted(out.items()))
