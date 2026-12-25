"""Làm mới dữ liệu demo (hợp đồng C4).

Trước đây không có cách nào dọn bàn trực giữa hai lần diễn tập ngoài tắt backend, và phát lại lần hai trộn tin
của kịch bản vào sự vụ cũ (audit r6). Làm mới qua POL-011, không sửa hay xóa dòng nhật ký nào: dòng
``DEMO_RESET`` khép chuỗi, chuỗi được cất vào ``ledger-archive/``, chuỗi mới ghi băm cuối của chuỗi cũ.
"""

from __future__ import annotations

import dataclasses
import threading
import time
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import ActorKind, Channel, IncidentState, Role, SenderKind, TeamStatus
from cuunan.domain.state_machine import Actor
from cuunan.ledger import GENESIS, DecisionLedger
from cuunan.policy import PolicyViolationError
from cuunan.replay.runner import ReplayRunner
from cuunan.service import CommandCenter, PlanDecision
from cuunan.service.center import NotFoundError
from cuunan.store.memory import MemoryStore
from tests.conftest import T0
from tests.intake_helpers import post_incident, submit
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC, _slow_scenario
from tests.test_center_flow import MSG_A
from tests.test_event_stream import read_stream
from tests.test_replay_control import scenario

S = IncidentState


def _busy_desk(center: CommandCenter, commander: Actor) -> dict[str, str]:
    """Bàn trực đã dùng: một sự vụ P1 đã giao đội, một tin gửi đi, một kế hoạch đã duyệt."""
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    team = center.incident(r.incident_id).assigned_team_id
    assert team is not None
    assert center.store.teams[team].status == TeamStatus.DANG_LAM_NHIEM_VU
    return {"incident_id": r.incident_id, "ticket": r.ticket_code, "team": team}


def _archives(center: CommandCenter) -> list:
    return sorted((center.settings.state_dir / "ledger-archive").glob("ledger-*.jsonl"))


def test_reset_clears_the_desk_restores_teams_and_opens_a_new_generation(center, commander):
    used = _busy_desk(center, commander)
    old_boot = center.store.boot_id
    boot_id = center.reset_demo(commander)
    assert boot_id == center.store.boot_id != old_boot
    store = center.store
    assert (len(store.incidents), len(store.messages), len(store.plans), len(store.outbox)) == (0, 0, 0, 0)
    assert center.pending_reviews() == []
    assert len(center.vault) == 0  # số điện thoại của người dân không ở lại sau buổi diễn tập
    assert store.teams[used["team"]].status == TeamStatus.SAN_SANG
    assert len(store.teams) == 2
    with pytest.raises(NotFoundError):
        center.ticket_status(used["ticket"])
    again = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    assert not again.merged  # không gộp vào sự vụ của buổi trước
    assert center.incident(again.incident_id).state == S.TRIAGED
    plan = center.propose_dispatch(commander)  # đồ thị điều động mới, đội lại rảnh
    assert [a["incident_id"] for a in plan["assignments"]] == [again.incident_id]


def test_reset_empties_every_table_the_store_has():
    """Bảng thêm sau này mà quên xóa thì buổi diễn tập sau thấy dữ liệu của buổi trước (đã xảy ra với đợt điểm danh)."""
    store = MemoryStore()
    tables = {f.name: getattr(store, f.name) for f in dataclasses.fields(store)}
    dicts = {name: t for name, t in tables.items() if isinstance(t, dict)}
    assert {"incidents", "checkin_rounds", "partner_handoffs"} <= dicts.keys()
    for table in dicts.values():
        table["cũ"] = "cũ"
    store.alerts_sent.add("cũ")
    store.reset()
    assert [name for name, t in dicts.items() if t] == []
    assert not store.alerts_sent


def test_reset_archives_the_chain_and_both_chains_verify(center, commander):
    _busy_desk(center, commander)
    before = list(center.ledger)
    center.reset_demo(commander)
    [archive] = _archives(center)
    closed = DecisionLedger(archive)  # nạp lại = kiểm toàn chuỗi
    entries = list(closed)
    assert entries[: len(before)] == before  # không dòng nào bị sửa hay xóa
    last = entries[-1]
    assert last.action == "DEMO_RESET"
    assert (last.actor_id, last.payload["role"]) == ("chi-huy-a", "chi_huy")
    assert (last.payload["incidents"], last.payload["messages"], last.payload["plans"]) == (1, 1, 1)
    assert last.payload["policy"] == ["POL-011"]
    assert last.payload["archive"] == archive.name
    [first] = list(center.ledger)
    assert (first.seq, first.prev_hash, first.action) == (0, GENESIS, "LEDGER:CHUOI_MOI")
    assert first.payload["previous_head"] == closed.head
    assert first.payload["previous_entries"] == len(entries)
    assert first.payload["boot_id"] == center.store.boot_id == last.payload["next_boot_id"]
    assert first.payload["reason"] == "DEMO_RESET"
    assert center.ledger.verify()


def test_persisted_ledger_file_is_moved_and_restarts_as_the_new_chain(settings, clock, commander):
    persisted = settings.model_copy(update={"persist_ledger": True})
    center = CommandCenter(persisted, use_configured_client=False, clock=clock)
    _busy_desk(center, commander)
    live = persisted.state_dir / "ledger.sqlite3"  # kho chỉ ghi thêm (F02 T016)
    old_head = center.ledger.head
    center.reset_demo(commander)
    [archive] = _archives(center)
    closed = list(DecisionLedger(archive))
    assert closed[-2].hash == old_head  # chuỗi cũ nguyên vẹn, thêm đúng một dòng DEMO_RESET
    assert closed[-1].action == "DEMO_RESET"
    reopened = DecisionLedger(live)  # backend khởi động lại sau khi làm mới: chuỗi mới, kiểm được
    assert [e.action for e in reopened] == ["LEDGER:CHUOI_MOI"]
    assert reopened.head == center.ledger.head


def test_reset_leaves_the_scenario_clock(center, commander, data_dir):
    runner = ReplayRunner(center)
    runner.run_sync(scenario(data_dir, [0, 600]))
    scenario_now = center.now()
    assert scenario_now != T0
    center.reset_demo(commander)
    assert center.now() == T0  # đồng hồ gốc của hệ thống, không còn giờ kịch bản


@pytest.mark.parametrize("who", [Role.TRUC_XA, Role.DOI_TRUONG])
def test_other_roles_are_refused_and_nothing_is_cleared(center, commander, who):
    used = _busy_desk(center, commander)
    boot = center.store.boot_id
    with pytest.raises(PolicyViolationError, match="POL-011"):
        center.reset_demo(Actor(ActorKind.HUMAN, "nguoi-khac", who))
    assert used["incident_id"] in center.store.incidents
    assert center.store.boot_id == boot
    assert _archives(center) == []
    last = list(center.ledger)[-1]
    assert (last.action, last.payload["requested"]) == ("POLICY:HOI_NGUOI", "LAM_MOI_DU_LIEU_DEMO")
    assert center.ledger.verify()


def test_real_operation_data_is_never_reset(settings, clock, commander):
    real = settings.model_copy(update={"cap_status": "Actual"})
    center = CommandCenter(real, use_configured_client=False, clock=clock)
    center.ingest(MSG_A, Channel.ZALO)
    with pytest.raises(PolicyViolationError, match="dữ liệu thật"):
        center.reset_demo(commander)
    assert len(center.store.incidents) == 1


def _lock_the_ledger_file(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Như trên Windows khi một chương trình khác đang mở tệp kho nhật ký: không chuyển tệp đi được."""
    import pathlib

    def locked(self, target):  # type: ignore[no-untyped-def]
        raise PermissionError(32, "The process cannot access the file", str(self))

    monkeypatch.setattr(pathlib.Path, "replace", locked)


def test_a_reset_that_cannot_archive_the_ledger_changes_nothing(
    settings, clock, commander, data_dir, monkeypatch
):
    """Rà soát r3/r7: DEMO_RESET từng được ghi trước bước chuyển tệp có thể lỗi; lỗi thì nhật ký ghi một lần làm mới
    chưa xảy ra, đồng hồ đã sang giờ thật mà sự vụ của kịch bản vẫn còn, và API trả 403 kèm lỗi hệ điều hành."""
    from cuunan.service.center import DemoResetFailedError

    persisted = settings.model_copy(update={"persist_ledger": True})
    center = CommandCenter(persisted, use_configured_client=False, clock=clock)
    ReplayRunner(center).run_sync(scenario(data_dir, [0, 600]))
    scenario_now, boot, count = center.now(), center.store.boot_id, len(center.store.incidents)
    _lock_the_ledger_file(monkeypatch)

    with pytest.raises(DemoResetFailedError) as err:
        center.reset_demo(commander)

    assert "Không làm mới được dữ liệu demo" in str(err.value)
    assert str(persisted.state_dir) not in str(err.value)  # không lộ đường dẫn tệp
    assert (center.store.boot_id, len(center.store.incidents), center.now()) == (boot, count, scenario_now)
    actions = [e.action for e in center.ledger]
    assert "DEMO_RESET" not in actions
    assert actions[-1] == "DEMO_RESET:THAT_BAI"
    assert list(center.ledger)[-1].payload["error"] == "PermissionError"
    assert _archives(center) == []
    assert center.ledger.verify()
    assert [e.action for e in DecisionLedger(persisted.state_dir / "ledger.sqlite3")] == actions


def _fill_the_disk(monkeypatch) -> None:
    """Mọi tệp lưu trữ mới mở được nhưng ghi vào thì hết chỗ, như ổ C đầy thật ngày 25/12/2026."""
    import errno
    import pathlib

    real_open = pathlib.Path.open

    def full(self, mode="r", *args, **kwargs):  # type: ignore[no-untyped-def]
        fh = real_open(self, mode, *args, **kwargs)
        if self.parent.name != "ledger-archive" or "x" not in mode:
            return fh
        fh.close()
        raise OSError(errno.ENOSPC, "No space left on device", str(self))

    monkeypatch.setattr(pathlib.Path, "open", full)


@pytest.mark.parametrize("persist", [True, False], ids=["kho", "bo-nho"])
def test_a_reset_on_a_full_disk_says_so_and_leaves_no_empty_archive(
    settings, clock, commander, monkeypatch, persist
):
    """Ổ đĩa đầy từng bị báo là "đang bị chương trình khác mở", và mỗi lần bấm để lại một tệp nhật ký rỗng."""
    from cuunan.service.center import DemoResetFailedError

    chosen = settings.model_copy(update={"persist_ledger": persist})
    center = CommandCenter(chosen, use_configured_client=False, clock=clock)
    with monkeypatch.context() as full_disk:
        _fill_the_disk(full_disk)
        with pytest.raises(DemoResetFailedError) as err:
            center.reset_demo(commander)
    assert "hết chỗ" in str(err.value)
    assert "chương trình khác" not in str(err.value)
    folder = center.settings.state_dir / "ledger-archive"
    assert [p.name for p in folder.iterdir()] == []
    assert center.ledger.verify()

    center.reset_demo(commander)  # dọn chỗ xong thì làm mới lại được, không phải khởi động lại
    assert len(list(folder.glob("*.jsonl"))) == 1
    assert center.ledger.verify()


def _sqlite_full(tmp_path) -> Exception:
    """Lỗi hết chỗ thật của SQLite (có ``sqlite_errorcode``), lấy từ một CSDL bị giới hạn số trang."""
    import sqlite3

    db = sqlite3.connect(tmp_path / "chat.db")
    try:
        db.execute("PRAGMA max_page_count = 2")
        db.execute("CREATE TABLE t (x)")
        db.execute("INSERT INTO t VALUES (?)", ("x" * 100_000,))
    except sqlite3.OperationalError as exc:
        return exc
    finally:
        db.close()
    raise AssertionError("CSDL thử không đầy")


# Từng chỗ cần đĩa khi cất nhật ký, theo thứ tự chạy
_STEPS = ["gop-wal", "tep-luu-tru", "mo-kho-moi", "dong-dau-chuoi-moi", "dong-khep-chuoi-cu"]


def _fail_at(monkeypatch, step: str, error: Exception) -> None:
    from cuunan.ledger import ledger as ledger_module
    from cuunan.ledger.store import SqliteLedgerStore

    def boom(*_args, **_kwargs):
        raise error

    connect, insert = SqliteLedgerStore._connect, SqliteLedgerStore.insert
    if step == "gop-wal":
        monkeypatch.setattr(SqliteLedgerStore, "checkpoint", boom)
    elif step == "tep-luu-tru":
        monkeypatch.setattr(ledger_module, "_write_lines", boom)
    elif step == "mo-kho-moi":
        opened: list[str] = []

        def first_fails(self):
            opened.append(self.path.name)
            return boom() if len(opened) == 1 else connect(self)

        monkeypatch.setattr(SqliteLedgerStore, "_connect", first_fails)
    else:
        action = {"dong-dau-chuoi-moi": "LEDGER:CHUOI_MOI", "dong-khep-chuoi-cu": "DEMO_RESET"}[step]
        monkeypatch.setattr(
            SqliteLedgerStore, "insert", lambda self, e: boom() if e.action == action else insert(self, e)
        )


@pytest.mark.parametrize("step", _STEPS)
def test_a_full_disk_at_any_step_leaves_the_desk_as_it_was(
    settings, clock, commander, monkeypatch, tmp_path, step
):
    """Rà soát PR 270: hết chỗ lúc gộp WAL từng để kho nhật ký ở trạng thái đã đóng, bàn trực không nhận tin mới được nữa; hết chỗ ở
    dòng đầu chuỗi mới thì máy nói "vẫn như trước" trong khi chuỗi cũ đã bị cất đi."""
    from cuunan.service.center import DemoResetFailedError

    persisted = settings.model_copy(update={"persist_ledger": True})
    center = CommandCenter(persisted, use_configured_client=False, clock=clock)
    center.ingest(MSG_A, Channel.WEB)
    before = [e.hash for e in center.ledger]
    with monkeypatch.context() as full_disk:
        _fail_at(full_disk, step, _sqlite_full(tmp_path))
        with pytest.raises(DemoResetFailedError, match="hết chỗ"):
            center.reset_demo(commander)

    assert [e.hash for e in center.ledger][: len(before)] == before
    assert [e.action for e in center.ledger][len(before) :] == ["DEMO_RESET:THAT_BAI"]
    folder = persisted.state_dir / "ledger-archive"
    assert [p.name for p in folder.iterdir()] == []
    assert center.ledger.verify()

    center.ingest("Nước tới mái, thôn Mỹ Xuân xã Hòa Thịnh, 3 người trên mái nhà", Channel.WEB)
    assert center.ledger.verify()  # đọc lại tệp kho: dòng mới nằm trên đĩa, không chỉ trong bộ nhớ
    center.reset_demo(commander)
    assert center.ledger.verify()
    assert len(list(folder.glob("*.jsonl"))) == 1


def test_a_disk_too_full_for_even_one_more_row_still_answers_why(
    settings, clock, commander, monkeypatch, tmp_path
):
    """Dòng DEMO_RESET:THAT_BAI ghi vào chính ổ đang đầy: nó hỏng thì người bấm vẫn phải biết lý do."""
    from cuunan.ledger.store import SqliteLedgerStore
    from cuunan.service.center import DemoResetFailedError

    persisted = settings.model_copy(update={"persist_ledger": True})
    center = CommandCenter(persisted, use_configured_client=False, clock=clock)
    center.ingest(MSG_A, Channel.WEB)
    before = [e.hash for e in center.ledger]
    error = _sqlite_full(tmp_path)

    def full(self, entry):
        raise error

    with monkeypatch.context() as full_disk:
        full_disk.setattr(SqliteLedgerStore, "insert", full)
        with pytest.raises(DemoResetFailedError, match="hết chỗ"):
            center.reset_demo(commander)
    assert [e.hash for e in center.ledger] == before
    center.ingest("Nước tới mái, thôn Mỹ Xuân xã Hòa Thịnh, 3 người trên mái nhà", Channel.WEB)
    assert center.ledger.verify()


# ------------------------------------------------------------------ qua HTTP
@pytest.fixture
def client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    monkeypatch.setattr(api, "SSE_POLL_S", 0.02)
    with TestClient(api.app) as c:
        yield c


def test_reset_endpoint_contract(client):
    posted = submit(client, {"text": MSG_A})
    assert client.post("/api/demo/reset").status_code == 401
    for who in (TRUC, DOI):
        r = client.post("/api/demo/reset", headers=who)
        assert r.status_code == 403
        assert r.json()["detail"] == "POL-011: Làm mới dữ liệu demo cần người chỉ huy hoặc quản trị"
    assert client.get(f"/api/tickets/{posted['ticket_code']}").status_code == 200
    r = client.post("/api/demo/reset", headers=CHI_HUY)
    assert r.status_code == 200
    body = r.json()
    assert body == {"ok": True, "boot_id": body["boot_id"]}
    assert client.get("/health").json()["boot_id"] == body["boot_id"]
    assert client.get("/api/incidents").json() == []
    assert client.get(f"/api/tickets/{posted['ticket_code']}").status_code == 404
    assert client.get("/api/ledger/verify").json() == {
        "valid": True,
        "entries": 1,
        "head": client.get("/api/ledger").json()[0]["hash"],
    }
    assert client.post("/api/demo/reset", headers=QUAN_TRI).status_code == 200


def test_reset_is_refused_while_a_replay_runs(client, data_dir):
    assert client.post("/api/replay/start", json=_slow_scenario(data_dir), headers=CHI_HUY).status_code == 200
    try:
        r = client.post("/api/demo/reset", headers=CHI_HUY)
        assert r.status_code == 409
        assert r.json()["detail"] == "Đang phát lại kịch bản: dừng phát lại trước khi làm mới dữ liệu demo"
        # Người không đủ quyền nhận 403 (không phải 409) và lần thử được POL-011 ghi nhật ký, kể cả khi đang phát lại.
        r = client.post("/api/demo/reset", headers=TRUC)
        assert r.status_code == 403
        assert "POL-011" in r.json()["detail"]
        refused = [e for e in client.get("/api/ledger").json() if e["action"].startswith("POLICY:")]
        assert refused[-1]["payload"]["requested"] == "LAM_MOI_DU_LIEU_DEMO"
    finally:
        client.post("/api/replay/stop", headers=CHI_HUY)
    assert client.post("/api/demo/reset", headers=CHI_HUY).status_code == 200
    replay = client.get("/api/replay").json()
    assert (replay["running"], replay["scenario_id"], replay["sent"]) == (False, None, 0)


def test_reset_endpoint_answers_409_in_vietnamese_when_the_ledger_file_is_busy(settings, monkeypatch):
    persisted = settings.model_copy(update={"persist_ledger": True})
    monkeypatch.setattr(api, "get_settings", lambda: persisted)
    with TestClient(api.app) as c:
        post_incident(c, MSG_A)
        _lock_the_ledger_file(monkeypatch)
        r = c.post("/api/demo/reset", headers=CHI_HUY)
        assert r.status_code == 409
        assert r.json()["detail"].startswith("Không làm mới được dữ liệu demo")
        assert len(c.get("/api/incidents").json()) == 1


def test_open_stream_gets_stream_reset_when_the_demo_is_reset(client):
    post_incident(client, MSG_A)
    fired = threading.Event()
    answer: dict[str, str] = {}

    def until(ev: list[dict]) -> bool:
        if not fired.is_set() and len(ev) >= 2:
            fired.set()
            answer.update(client.post("/api/demo/reset", headers=CHI_HUY).json())
        return any(e["event"] == "stream.reset" for e in ev)

    got = read_stream(client, "/api/events?since=0", until)
    reset = next(e for e in got if e["event"] == "stream.reset")
    assert reset["data"]["boot_id"] == answer["boot_id"]
    assert "id" not in reset


def test_reset_timestamp_of_the_new_chain_is_the_real_clock(client):
    post_incident(client, MSG_A)
    client.post("/api/demo/reset", headers=CHI_HUY)
    [first] = client.get("/api/ledger").json()
    at = datetime.fromisoformat(first["at"])
    assert abs((datetime.now(UTC) - at).total_seconds()) < 60


def test_second_replay_through_the_api_asks_for_a_reset_first(client, data_dir):
    body = {**_slow_scenario(data_dir), "speed": 100_000, "limit": 1}
    assert client.post("/api/replay/start", json=body, headers=CHI_HUY).status_code == 200
    deadline = time.monotonic() + 10
    while client.get("/api/replay").json()["running"] and time.monotonic() < deadline:
        time.sleep(0.02)
    again = client.post("/api/replay/start", json=body, headers=CHI_HUY)
    assert again.status_code == 409
    assert "Bấm “Làm mới dữ liệu demo” rồi phát lại" in again.json()["detail"]
    assert client.post("/api/demo/reset", headers=CHI_HUY).status_code == 200
    assert client.post("/api/replay/start", json=body, headers=CHI_HUY).status_code == 200
