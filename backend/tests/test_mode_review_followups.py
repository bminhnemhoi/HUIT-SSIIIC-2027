"""Các điểm nhỏ từ bản rà PR #153 (F19): POL-013 tự tính hướng đổi, giờ của MODE:KHOI_DONG, bước tắt vết khi hạ OFFLINE,
nhãn chế độ đọc từ một bản chụp.
"""

from __future__ import annotations

import itertools
from datetime import datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import OperatingMode as M
from cuunan.domain.enums import ActorKind, Channel, Role, SenderKind, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.domain.state_machine import Actor
from cuunan.modes import ModeChangeRequest, ModeSnapshot, ModeState, direction_of
from cuunan.policy.rules import pol_013_mode_change
from cuunan.service.center import CommandCenter
from cuunan.service.durable import RESTORE_ACTION
from tests.conftest import Clock
from tests.durable_tools import durable, kill
from tests.test_center_flow import MSG_A

CHI_HUY = Actor(ActorKind.HUMAN, "cb-chihuy-01", Role.CHI_HUY)
TRUC = Actor(ActorKind.HUMAN, "cb-truc-01", Role.TRUC_XA)
REASON = "Mạng hội trường đã ổn định"


def _action(kind: ActorKind, actor_id: str, role: Role | None, payload: dict[str, Any]) -> ProposedAction:
    return ProposedAction(
        action="DOI_CHE_DO", actor_kind=kind, actor_id=actor_id, actor_role=role, payload=payload
    )


def _payload(from_mode: Any, to_mode: Any, direction: str, reason: str = REASON) -> dict[str, Any]:
    return {"from_mode": from_mode, "to_mode": to_mode, "direction": direction, "reason": reason}


# ------------------------------------------------------------------ POL-013 tự tính hướng đổi
@pytest.mark.parametrize(
    ("kind", "actor_id", "role"),
    [
        (ActorKind.HUMAN, "cb-truc-01", Role.TRUC_XA),
        (ActorKind.SYSTEM, pol_013_mode_change.MONITOR_ID, None),
    ],
    ids=["truc_xa", "mode-monitor"],
)
@pytest.mark.parametrize(
    ("from_mode", "to_mode", "claimed"),
    [("OFFLINE", "ONLINE", "ha"), ("DEGRADED", "ONLINE", "giu"), ("OFFLINE", "DEGRADED", "giu")],
)
def test_a_raise_labelled_as_lower_is_blocked_for_actors_who_may_only_lower(
    kind, actor_id, role, from_mode, to_mode, claimed
):
    verdict = pol_013_mode_change.evaluate(
        _action(kind, actor_id, role, _payload(from_mode, to_mode, claimed))
    )
    assert verdict is not None
    assert verdict.verdict == Verdict.CHAN


def test_a_label_that_disagrees_with_the_modes_is_blocked_even_when_it_would_be_stricter():
    """Nhãn nâng cho một lần hạ không làm quyền hẹp đi: payload sai thì chặn, không đoán."""
    verdict = pol_013_mode_change.evaluate(
        _action(ActorKind.HUMAN, "cb-chihuy-01", Role.CHI_HUY, _payload("ONLINE", "OFFLINE", "nang"))
    )
    assert verdict is not None
    assert verdict.verdict == Verdict.CHAN


@pytest.mark.parametrize(
    "payload",
    [
        {"to_mode": "OFFLINE", "direction": "ha", "reason": REASON},
        {"from_mode": "ONLINE", "direction": "ha", "reason": REASON},
        _payload("ONLINE", "KHONG-CO", "ha"),
        _payload(None, "OFFLINE", "ha"),
        _payload(3, "OFFLINE", "ha"),
    ],
    ids=["thieu-from", "thieu-to", "che-do-la", "from-none", "from-so"],
)
def test_missing_or_unknown_modes_are_blocked(payload):
    verdict = pol_013_mode_change.evaluate(_action(ActorKind.HUMAN, "cb-chihuy-01", Role.CHI_HUY, payload))
    assert verdict is not None
    assert verdict.verdict == Verdict.CHAN


@pytest.mark.parametrize(("a", "b"), list(itertools.product(M, M)))
def test_the_rule_and_the_service_agree_on_direction_for_every_pair(a, b):
    """Hai nơi tính hướng (luật không nhập từ ``cuunan.modes`` để khỏi vòng nhập): kiểm cho khớp từng cặp chế độ."""
    verdict = pol_013_mode_change.evaluate(
        _action(
            ActorKind.HUMAN,
            "cb-chihuy-01",
            Role.CHI_HUY,
            _payload(a.value, b.value, direction_of(a, b)),
        )
    )
    assert verdict is not None
    assert verdict.verdict == Verdict.CHO_PHEP


# ------------------------------------------------------------------ MODE:KHOI_DONG không cũ hơn bản ghi đứng trước
class SteppingClock(Clock):
    """Mỗi lần đọc giờ là một giây trôi qua: bản ghi nào dùng giờ cũ sẽ lộ ra."""

    def __call__(self) -> datetime:
        self.t += timedelta(seconds=1)
        return self.t


def test_startup_entry_is_not_older_than_the_restore_entry_before_it(settings):
    cfg = durable(settings)
    first = CommandCenter(cfg, use_configured_client=False, clock=SteppingClock())
    first.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    boundary = len(list(first.ledger))
    resume_at = first.now() + timedelta(hours=1)
    kill(first)

    second = CommandCenter(cfg, use_configured_client=False, clock=SteppingClock(resume_at))
    try:
        boot = [e for e in second.ledger if e.seq >= boundary]  # seq đếm từ 0
        assert RESTORE_ACTION in [e.action for e in boot]
        assert boot[-1].action == "MODE:KHOI_DONG"
        stamps = [e.at for e in boot]
        assert stamps == sorted(stamps), [(e.action, e.at.isoformat()) for e in boot]
    finally:
        kill(second)


# ------------------------------------------------------------------ hạ OFFLINE: bước tắt vết là một phần của lần đổi
def _req(a: M, b: M) -> ModeChangeRequest:
    return ModeChangeRequest(from_mode=a, to_mode=b, reason=REASON)


def test_a_failing_tracing_switch_keeps_the_mode_and_the_ledger_in_step(settings, monkeypatch):
    broken = {"on": True}

    def switch_off_tracing() -> None:
        if broken["on"]:
            raise RuntimeError("không tắt được vết")

    monkeypatch.setattr(CommandCenter, "_disable_remote_tracing", staticmethod(switch_off_tracing))
    center = CommandCenter(settings.model_copy(update={"mode": M.ONLINE}), use_configured_client=False)
    with pytest.raises(RuntimeError, match="không tắt được vết"):
        center.modes.change(_req(M.ONLINE, M.OFFLINE), TRUC)
    # chưa tắt được vết thì chưa hạ: chế độ, nhật ký và sự kiện cùng đứng nguyên
    assert center.mode_state.mode == M.ONLINE
    assert "MODE:DOI" not in [e.action for e in center.ledger]
    assert not [e for e in center.store.events_since(0) if e.kind == "mode.changed"]

    # bấm lại khi bước tắt vết chạy được: lần đổi thành công, không bị 409 vì lần trước
    broken["on"] = False
    center.modes.change(_req(M.ONLINE, M.OFFLINE), TRUC)
    assert center.mode_state.mode == M.OFFLINE
    assert [e.action for e in center.ledger].count("MODE:DOI") == 1


# ------------------------------------------------------------------ nhãn chế độ đọc từ một bản chụp
def test_mode_note_can_be_asked_for_a_given_mode(center):
    assert center.mode == M.OFFLINE
    assert center.mode_note(M.OFFLINE) == ""
    assert center.mode_note(M.ONLINE) == "không có mô hình đám mây"  # không máy khách đám mây
    assert center.mode_note() == ""  # không tham số: chế độ lúc chạy, như trước


class _FlippingState:
    """Mỗi lần đọc là một bản chụp riêng: giờ đổi tăng một giây, chế độ đổi xen kẽ ONLINE/OFFLINE. Nhờ vậy ba trường của
    một phản hồi có cùng nguồn hay không đọc được từ chính phản hồi, bất kể trước đó có bao nhiêu nơi khác đã đọc."""

    def __init__(self, real: ModeState) -> None:
        self._real = real
        self._base = real.get().changed_at
        self.calls = 0

    def get(self) -> ModeSnapshot:
        self.calls += 1
        snap = self._real.get()
        mode = M.ONLINE if self.calls % 2 else M.OFFLINE
        return ModeSnapshot(
            mode, self._base + timedelta(seconds=self.calls), snap.changed_by, snap.reason, snap.kind
        )

    @property
    def mode(self) -> M:
        return self.get().mode

    def read_number(self, changed_at: str) -> int:
        return round((datetime.fromisoformat(changed_at) - self._base).total_seconds())


def _assert_one_snapshot(flipping: _FlippingState, body: dict[str, Any], changed_at_key: str) -> None:
    n = flipping.read_number(body[changed_at_key])
    expected_mode = "ONLINE" if n % 2 else "OFFLINE"
    assert body["mode"] == expected_mode, f"mode và giờ đổi lấy từ hai lần đọc khác nhau: {body}"
    expected_note = "" if expected_mode == "OFFLINE" else "không có mô hình đám mây"
    assert body["mode_note"] == expected_note, f"mode_note lấy từ lần đọc khác với mode: {body}"


@pytest.fixture
def client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def test_get_mode_reports_mode_note_and_time_from_one_snapshot(client):
    center = client.app.state.center
    center.mode_state = flipping = _FlippingState(center.mode_state)
    _assert_one_snapshot(flipping, client.get("/api/mode").json(), "changed_at")


def test_health_reports_mode_note_and_time_from_one_snapshot(client):
    center = client.app.state.center
    center.mode_state = flipping = _FlippingState(center.mode_state)
    _assert_one_snapshot(flipping, client.get("/health").json(), "mode_changed_at")
