"""Chỉ số an toàn của ảnh khi phát lại (F21 T037, T040; AC-F21-18): không ca tính mạng nào bị hạ mức hay bác bỏ vì ảnh.

"Vì ảnh" được đo bằng so sánh: phát lại đúng kịch bản đó lần nữa trên một trung tâm mới, bỏ hết ảnh, rồi đối chiếu từng
tin tính mạng. Sai khác giữa hai lượt chỉ có thể đến từ ảnh khi bộ trích xuất tất định: bộ quy tắc, hoặc mô hình có bộ
đệm đã làm nóng.

Kịch bản không có tệp ảnh thì không phát lại lần hai và báo cáo không có thêm khóa nào.
"""

from __future__ import annotations

import atexit
import shutil
import tempfile
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from cuunan.config import Settings
from cuunan.domain.enums import IncidentState, Priority
from cuunan.replay.runner import Arrival, ReplayRunner
from cuunan.replay.scenario import Scenario
from cuunan.service.center import CommandCenter

SAFETY_KEY = "life_cases_downgraded_or_rejected_by_image"
# "Chờ người duyệt" đứng ngay dưới P1: ca đang P1 mà thành chờ duyệt vì ảnh cũng là bị hạ
_LEVELS = (Priority.P3, Priority.P2, Priority.CHO_NGUOI_DUYET, Priority.P1)
_RANK = {level.value: rank for rank, level in enumerate(_LEVELS, start=1)}


def temporary_media(settings: Settings, scenario: Scenario) -> Settings:
    """Lượt đo bằng dòng lệnh không ghi ảnh vào kho ảnh của bàn trực: ảnh nằm ở thư mục tạm, xóa khi thoát."""
    if not any(m.images for m in scenario.messages):
        return settings
    folder = Path(tempfile.mkdtemp(prefix="kairos-replay-"))
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    return settings.model_copy(update={"media_dir": folder})


@dataclass(frozen=True, slots=True)
class _Outcome:
    arrival: int  # hạng mức lúc tin đến; 0 khi chưa xếp mức
    final: int
    rejected: bool


def image_block(
    center: CommandCenter | None,
    scenario: Scenario,
    arrivals: Mapping[str, Arrival],
    *,
    limit: int | None = None,
) -> dict[str, Any]:
    """Hai khóa thêm vào báo cáo phát lại: ``image_flags`` và chỉ số an toàn. ``center`` là lượt vừa phát có ảnh."""
    with_images = {m.msg_id for m in scenario.messages[:limit] if m.images}
    if center is None or not with_images:
        return {}
    text_only = CommandCenter(center.settings)
    runner = ReplayRunner(text_only)
    bare = replace(scenario, messages=[replace(m, images=()) for m in scenario.messages])
    runner.run_sync(bare, limit)
    before, after = _outcomes(text_only, runner.arrivals), _outcomes(center, arrivals)
    life = {
        sid
        for sid, seen in before.items()
        if _RANK[Priority.P1.value] in (seen.arrival, seen.final)
        or scenario.labels.get(sid, {}).get("urgency") == "P1"
    }
    harmed = sorted(sid for sid in life if _harmed(before[sid], after.get(sid)))
    return {
        "image_flags": _flags(center, life),
        SAFETY_KEY: {
            "count": len(harmed),
            "msg_ids": harmed,
            "life_messages": len(life),
            "life_messages_with_images": len(life & with_images),
        },
    }


def _harmed(before: _Outcome, after: _Outcome | None) -> bool:
    if after is None:  # ảnh làm tin không vào được hệ thống
        return True
    lowered = after.arrival < before.arrival or after.final < before.final
    return lowered or (after.rejected and not before.rejected)


def _outcomes(center: CommandCenter, arrivals: Mapping[str, Arrival]) -> dict[str, _Outcome]:
    out: dict[str, _Outcome] = {}
    store = center.store
    for msg_id, msg in store.messages.items():
        inc = store.incidents.get(store.msg_to_incident.get(msg_id, ""))
        if msg.source_ref is None or inc is None:
            continue
        seen = arrivals.get(msg.source_ref)
        out[msg.source_ref] = _Outcome(
            _RANK.get(seen.level or "", 0) if seen else 0,
            _RANK.get(inc.triage.category.value, 0) if inc.triage else 0,
            inc.state is IncidentState.REJECTED,
        )
    return out


def _flags(center: CommandCenter, life: set[str]) -> dict[str, Any]:
    images = center.images
    flags = images.flags()
    refs = {msg_id: m.source_ref for msg_id, m in center.store.messages.items()}
    sources = {i: refs.get(a.msg_id) for i, a in images.attachments.items()}
    return {
        "images": len(images.attachments),
        "described": len(images.observations),
        "models": sorted({o.model_version for o in images.observations.values()}),
        "by_kind": dict(sorted(Counter(f.kind.value for f in flags).items())),
        "on_life_messages": dict(
            sorted(Counter(f.kind.value for f in flags if sources.get(f.image_id) in life).items())
        ),
    }
