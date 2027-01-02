"""Hàng rào của sa bàn (F40 T030, AC-F40-15, SC-006): kết quả mô phỏng không bao giờ là đầu vào của một quyết định.

``service/center.py`` và ``service/households.py`` được phép biết sa bàn: nơi lắp ráp và nơi hợp hàng rà soát."""

from __future__ import annotations

import ast
import itertools
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import cuunan
from cuunan.config import get_settings
from cuunan.domain import models
from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor
from cuunan.replay.runner import ReplayRunner
from cuunan.replay.scenario import load_scenario
from cuunan.sandbox import service as sandbox_service
from cuunan.service import CommandCenter
from tests.conftest import TZ, Clock
from tests.sandbox_helpers import write_package

SRC = Path(cuunan.__file__).resolve().parent
S1 = "S1-dong-dak-lak-2025-11"
COMMANDER = Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)
DECISION_PATH = ("triage", "fusion", "dispatch", "graph", "policy", "extraction", "intake", "comms", "domain")


def _imports(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found |= {node.module, *(f"{node.module}.{a.name}" for a in node.names)}
    return found


def test_sandbox_not_imported_by_decision_path():
    files = [p for d in DECISION_PATH for p in (SRC / d).rglob("*.py")]
    assert len(files) > 40, "không thấy mã của đường quyết định; tên thư mục đã đổi"
    guilty = [str(p.relative_to(SRC)) for p in files if any("sandbox" in name for name in _imports(p))]
    assert guilty == []


def test_only_the_wiring_reads_the_sandbox():
    """Ngoài gói ``sandbox`` và router của nó, chỉ các tệp lắp ráp được nhắc tới ``sandbox``."""
    users = {
        str(p.relative_to(SRC)).replace("\\", "/")
        for p in SRC.rglob("*.py")
        if "sandbox" in p.read_text(encoding="utf-8") and "sandbox" not in str(p.relative_to(SRC))
    }
    assert users <= {
        "api/main.py",
        "auth/permissions.py",
        "config.py",
        "domain/households.py",
        "service/center.py",
        "service/durable.py",
        "service/households.py",
    }


def _replayed(tmp_path: Path, *, simulate: bool) -> tuple[list[tuple], list[tuple]]:
    """Phát lại S1 bằng bộ quy tắc rồi đề xuất điều động; ``simulate`` thì kéo mực và chốt danh sách trước, trong và sau."""
    s = get_settings().model_copy(
        update={"llm_provider": "none", "geo_provider": "none", "sandbox_dir": tmp_path / "sa-ban"}
    )
    before = Clock(
        datetime(2025, 11, 19, 12, 0, tzinfo=TZ)
    )  # trước giờ gốc của S1, để phát lại không làm đồng hồ lùi
    center = CommandCenter(s, use_configured_client=False, clock=before)

    def drag() -> None:
        if simulate:
            for delta in (-100, 0, 300):
                center.sandbox.stage(delta, COMMANDER)
            token = center.sandbox.preview(300, COMMANDER).preview_token
            assert center.sandbox.create_watch(300, token, COMMANDER).household_ids

    drag()
    ReplayRunner(center).run_sync(load_scenario(s.data_dir, S1))
    drag()
    plan = center.propose_dispatch(COMMANDER)
    order = sorted(center.store.incidents.values(), key=lambda i: (i.first_reported_at, i.incident_id))
    number = {i.incident_id: n for n, i in enumerate(order)}
    return (
        [(i.state, i.triage and i.triage.model_dump(exclude={"incident_id", "evidence_ids"})) for i in order],
        sorted((number[a["incident_id"]], a["team_id"]) for a in plan["assignments"]),
    )


def test_stage_change_keeps_triage(tmp_path, monkeypatch):
    """Cùng tin vào thì mức ưu tiên, trạng thái và đội được giao không đổi, dù có kéo mực hay chốt danh sách."""
    write_package(tmp_path / "sa-ban")

    def replay(*, simulate: bool):
        # Mã sự vụ ngẫu nhiên quyết định đội nào thắng khi hai đội ngang giá, nên hai lượt so nhau phải sinh cùng dãy mã
        ids, watch_ids = itertools.count(1), itertools.count(1)
        monkeypatch.setattr(models, "uuid4", lambda: SimpleNamespace(hex=f"{next(ids):032d}"[::-1]))
        monkeypatch.setattr(sandbox_service, "new_id", lambda prefix: f"{prefix}-{next(watch_ids)}")
        return _replayed(tmp_path, simulate=simulate)

    plain = replay(simulate=False)
    assert plain[1], "phương án không giao đội nào thì phép so không nói lên điều gì"
    assert replay(simulate=True) == plain
