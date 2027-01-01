"""Danh sách theo dõi mô phỏng (F40 T035–T037): xem trước, ghi, thay, xóa, hết hiệu lực; chỉ người chỉ huy."""

from __future__ import annotations

import pytest

from cuunan.auth.permissions import RoleDeniedError
from cuunan.config import Settings
from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.service import CommandCenter
from cuunan.service.center import TeamActionError
from tests.sandbox_helpers import at, grid, write_package
from tests.test_household_review import hh
from tests.test_ledger_catalogue import CATALOGUE

S = HouseholdState


@pytest.fixture
def ready(settings: Settings, clock, tmp_path) -> CommandCenter:
    settings.sandbox_dir = write_package(tmp_path / "sa-ban")
    center = CommandCenter(settings, use_configured_client=False, clock=clock)
    center.households.load(
        [
            hh("NGAP", at=at(100)),  # đang ở vùng ngập thật: đã có trong hàng rà soát
            hh("SAP-1", at=at(300)),  # ngoài vùng ngập thật, nước lên 50 cm nữa thì tới
            hh("SAP-2", at=at(310), cannot_self_move=True),
            hh("SAP-RO", at=at(306)),
            hh("CAO", at=at(430)),
        ]
    )
    center.households.record_status("SAP-RO", S.DA_SO_TAN, StatusSource.CAN_BO, "truc-b", clock())
    return center


def pin(center: CommandCenter, actor, delta: int = 50):
    return center.sandbox.create_watch(delta, center.sandbox.preview(delta, actor).preview_token, actor)


def actions(center: CommandCenter) -> list[str]:
    return [e.action for e in center.ledger if e.action.startswith("SANDBOX:")]


def test_preview_counts(ready, commander):
    p = ready.sandbox.preview(50, commander)
    assert (p.to_add, p.skipped_known, p.already_in_review) == (2, 1, 1)
    assert p.dataset_version == ready.sandbox.meta(commander)["dataset"]["version"]
    assert p.preview_token == ready.sandbox.preview(50, commander).preview_token
    assert ready.sandbox.active_watch(commander) is None  # xem trước không ghi gì
    assert actions(ready) == []


def test_watch_creates_no_incident_or_message(ready, commander):
    before = (len(ready.store.incidents), len(ready.store.messages), len(ready.ledger))
    watch = pin(ready, commander)
    assert watch.household_ids == ["SAP-2", "SAP-1"] or watch.household_ids == ["SAP-1", "SAP-2"]
    assert (watch.delta_cm_at_creation, watch.created_by, watch.active) == (50, "chi-huy-a", True)
    assert (len(ready.store.incidents), len(ready.store.messages)) == before[:2]
    (entry,) = list(ready.ledger)[before[2] :]  # đúng một bản ghi, không có bản ghi gửi tin hay giao đội
    assert entry.action == "SANDBOX:WATCH_CREATED"
    assert entry.payload == {
        "watch_id": watch.watch_id,
        "commune_code": watch.commune_code,
        "stage_abs_cm": watch.stage_abs_cm,
        "delta_cm": 50,
        "dataset_version": watch.dataset_version,
        "count": 2,
    }


def test_stale_token_409(ready, commander, clock):
    token = ready.sandbox.preview(50, commander).preview_token
    ready.households.record_status("SAP-1", S.DA_SO_TAN, StatusSource.CAN_BO, "truc-b", clock())
    with pytest.raises(TeamActionError) as refused:
        ready.sandbox.create_watch(50, token, commander)
    assert (refused.value.code, refused.value.status_code) == ("sandbox_preview_stale", 409)
    assert ready.sandbox.active_watch(commander) is None
    assert actions(ready) == []


def test_nothing_to_add_writes_nothing(ready, commander, clock):
    for hid in ("SAP-1", "SAP-2"):
        ready.households.record_status(hid, S.DA_SO_TAN, StatusSource.CAN_BO, "truc-b", clock())
    token = ready.sandbox.preview(50, commander).preview_token
    with pytest.raises(TeamActionError) as refused:
        ready.sandbox.create_watch(50, token, commander)
    assert refused.value.code == "sandbox_nothing_to_add"
    assert actions(ready) == []


def test_duty_officer_cannot_watch(ready, operator, commander):
    watch = pin(ready, commander)
    logged = len(actions(ready))
    for call in (
        lambda: ready.sandbox.preview(50, operator),
        lambda: ready.sandbox.create_watch(50, "x", operator),
        lambda: ready.sandbox.clear_watch(operator),
    ):
        with pytest.raises(RoleDeniedError):
            call()
    assert len(actions(ready)) == logged
    assert ready.sandbox.active_watch(operator) == watch  # cán bộ trực vẫn xem được


def test_single_active_watch(ready, commander, clock):
    first = pin(ready, commander)
    clock.advance(minutes=5)
    second = pin(ready, commander, 140)
    assert ready.sandbox.active_watch(commander) == second
    (old,) = [w for w in ready.sandbox.watches() if w.watch_id == first.watch_id]
    assert (old.active, old.ended_reason, old.ended_at) == (False, "bi_thay", clock())
    replaced = [e for e in ready.ledger if e.action == "SANDBOX:WATCH_REPLACED"]
    assert [e.payload["replaced_watch_id"] for e in replaced] == [first.watch_id]

    ready.sandbox.clear_watch(commander)
    assert ready.sandbox.active_watch(commander) is None
    ready.sandbox.clear_watch(commander)  # xóa lần nữa: không có gì để xóa, không ghi thêm
    assert actions(ready) == ["SANDBOX:WATCH_CREATED", "SANDBOX:WATCH_REPLACED", "SANDBOX:WATCH_CLEARED"]
    assert [w.ended_reason for w in ready.sandbox.watches()] == ["bi_thay", "bi_xoa"]
    assert set(actions(ready)) <= CATALOGUE


def test_episode_close_expires_watch(ready, commander):
    watch = pin(ready, commander)
    closed = ready.households.close_episode(commander)
    assert ready.sandbox.active_watch(commander) is None
    (old,) = ready.sandbox.watches()
    assert (old.watch_id, old.ended_reason) == (watch.watch_id, "dong_dot")
    (entry,) = [e for e in ready.ledger if e.action == "SANDBOX:WATCH_EXPIRED"]
    assert entry.payload == {"watch_id": watch.watch_id, "episode_id": closed}


def test_watch_keeps_dataset_version(ready, commander, tmp_path):
    """AC-F40-32: dữ liệu dựng lại hay mực nền tính lại thì danh sách đã chốt không đổi."""
    watch = pin(ready, commander)
    write_package(tmp_path / "sa-ban", hand=grid() + 200)
    ready.flood = type(ready.flood)([], "trong")
    assert ready.sandbox.active_watch(commander) == watch
    assert ready.sandbox.meta(commander)["dataset"]["version"] != watch.dataset_version


def test_watch_survives_a_restart(settings, clock, tmp_path, commander):
    settings.sandbox_dir = write_package(tmp_path / "sa-ban")
    durable = settings.model_copy(
        update={"store_backend": "sqlite", "checkpoint_backend": "sqlite", "persist_ledger": True}
    )
    first = CommandCenter(durable, use_configured_client=False, clock=clock)
    first.households.load([hh("SAP-1", at=at(300))])
    watch = pin(first, commander)
    first.close()
    second = CommandCenter(durable, use_configured_client=False, clock=clock)
    try:
        assert second.sandbox.active_watch(commander) == watch
        assert [r.basis for r in second.households.review_queue()] == ["mo_phong"]
    finally:
        second.close()
