"""Trạng thái chế độ lúc chạy và dịch vụ đổi chế độ (F19 T006, T011, T016; AC-F19-06, AC-F19-10, FR-015)."""

from __future__ import annotations

import contextlib
import threading
from datetime import UTC, datetime

import pytest

from cuunan.config import OperatingMode as M
from cuunan.domain.enums import ActorKind, Channel, Role
from cuunan.domain.state_machine import Actor
from cuunan.modes import ModeChangeRequest, ModeConflictError, ModeState, direction_of
from cuunan.policy import PolicyViolationError
from cuunan.service.center import CommandCenter

AT = datetime(2026, 12, 17, 8, 0, tzinfo=UTC)
CHI_HUY = Actor(ActorKind.HUMAN, "cb-chihuy-01", Role.CHI_HUY)
TRUC = Actor(ActorKind.HUMAN, "cb-truc-01", Role.TRUC_XA)
REASON = "Mạng hội trường đã ổn định"
TEXT = "Nha ba em o xa Hoa Thinh huyen Tay Hoa Phu Yen nuoc len, co em be 2 thang"
TEXT2 = "Nha ong Sau o xa Hoa Thinh huyen Tay Hoa Phu Yen nuoc len cao, co cu gia 80 tuoi"


def _req(a: M, b: M, reason: str = REASON) -> ModeChangeRequest:
    return ModeChangeRequest(from_mode=a, to_mode=b, reason=reason)


@pytest.fixture
def center(settings):
    return CommandCenter(settings, use_configured_client=False)


def test_direction_uses_the_rank_offline_degraded_online():
    assert direction_of(M.ONLINE, M.DEGRADED) == "ha"
    assert direction_of(M.DEGRADED, M.OFFLINE) == "ha"
    assert direction_of(M.OFFLINE, M.ONLINE) == "nang"
    assert direction_of(M.DEGRADED, M.DEGRADED) == "giu"


def test_state_starts_from_the_configured_mode_and_compare_and_set_is_atomic():
    st = ModeState(M.OFFLINE, AT)
    snap = st.get()
    assert (snap.mode, snap.kind, snap.changed_by) == (M.OFFLINE, "khoi_dong", "system:khoi-dong")
    assert st.compare_and_set(M.OFFLINE, M.DEGRADED, "human:x:chi_huy", REASON, "tay", AT)
    assert not st.compare_and_set(
        M.OFFLINE, M.ONLINE, "human:y:chi_huy", REASON, "tay", AT
    )  # from_mode đã cũ
    assert st.mode == M.DEGRADED


def test_startup_writes_exactly_one_startup_entry_and_a_restart_returns_to_config(center, settings):
    assert [e.action for e in center.ledger].count("MODE:KHOI_DONG") == 1
    center.modes.change(_req(M.OFFLINE, M.DEGRADED), CHI_HUY)
    again = CommandCenter(settings, use_configured_client=False)  # tiến trình mới: AC-F19-10
    assert again.mode_state.mode == settings.mode == M.OFFLINE


def test_a_change_logs_one_entry_with_the_masked_reason_and_emits_one_event(center):
    center.modes.change(_req(M.OFFLINE, M.ONLINE, "Gọi anh Ba 0900000123 báo mạng ổn"), CHI_HUY)
    [entry] = [e for e in center.ledger if e.action == "MODE:DOI"]
    assert entry.payload["kind"] == "tay"
    assert "0900000123" not in entry.payload["reason"]
    events = [e for e in center.store.events_since(0) if e.kind == "mode.changed"]
    assert len(events) == 1
    assert events[0].data["mode"] == "ONLINE"
    assert events[0].data["from_mode"] == "OFFLINE"
    assert events[0].data["changed_by"] == "human:cb-chihuy-01:chi_huy"
    assert "0900000123" not in str(events[0].data)
    assert center.ledger.verify()


def test_refused_change_is_logged_by_the_gate_and_changes_nothing(center):
    with pytest.raises(PolicyViolationError):
        center.modes.change(_req(M.OFFLINE, M.ONLINE), TRUC)
    assert center.mode_state.mode == M.OFFLINE
    assert [e.action for e in center.ledger if e.action.startswith("MODE:")] == ["MODE:KHOI_DONG"]
    assert any(e.action == "POLICY:CHAN" for e in center.ledger)
    assert not [e for e in center.store.events_since(0) if e.kind == "mode.changed"]


def test_concurrent_switches_exactly_one_wins(center):
    results: list[str] = []
    barrier = threading.Barrier(8)

    def go(to: M) -> None:
        barrier.wait()
        try:
            center.modes.change(_req(M.OFFLINE, to), CHI_HUY)
            results.append("ok")
        except ModeConflictError:
            results.append("conflict")

    threads = [threading.Thread(target=go, args=(M.DEGRADED if i % 2 else M.ONLINE,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count("ok") == 1
    assert results.count("conflict") == 7
    actions = [e.action for e in center.ledger]
    assert actions.count("MODE:DOI") == 1
    assert actions.count("MODE:XUNG_DOT") == 7
    assert center.ledger.verify()


def test_extraction_reads_the_runtime_mode_per_message(center):
    """Đổi chế độ có hiệu lực ở tin kế tiếp và bản ghi EXTRACT ghi đúng chế độ đã áp dụng (AC-F19-06, FR-015)."""
    center.ingest(TEXT, Channel.WEB)
    center.modes.change(_req(M.OFFLINE, M.DEGRADED), CHI_HUY)
    center.ingest(TEXT2, Channel.WEB)
    modes = [e.payload["mode"] for e in center.ledger if e.action == "EXTRACT"]
    assert modes == ["OFFLINE", "DEGRADED"]


def test_get_mode_serves_the_masked_reason_not_the_raw_one(center):
    center.modes.change(_req(M.OFFLINE, M.DEGRADED, "Gọi anh Ba 0900000123 báo mạng ổn"), CHI_HUY)
    assert "0900000123" not in center.mode_state.get().reason
    assert "[SĐT]" in center.mode_state.get().reason


@pytest.mark.parametrize("reason", ["\u200b\u200b\u200b", "\ufeff\u200b a\u200b", "\u200e\u200e\u200e\u200e"])
def test_a_reason_of_invisible_characters_is_not_a_reason(reason):
    with pytest.raises(ValueError, match="ít nhất 3"):
        _req(M.OFFLINE, M.DEGRADED, reason)


def test_lowering_to_offline_at_runtime_disables_remote_tracing(settings, monkeypatch):
    calls: list[int] = []
    monkeypatch.setattr(CommandCenter, "_disable_remote_tracing", staticmethod(lambda: calls.append(1)))
    center = CommandCenter(settings.model_copy(update={"mode": M.ONLINE}), use_configured_client=False)
    assert calls == []  # ONLINE lúc khởi động: chưa tắt
    center.modes.change(_req(M.ONLINE, M.OFFLINE), TRUC)
    assert calls == [1]


def test_event_carries_the_same_note_as_get_mode(settings):
    center = CommandCenter(settings, use_configured_client=False)  # không có máy khách đám mây
    center.modes.change(_req(M.OFFLINE, M.ONLINE), CHI_HUY)
    [event] = [e for e in center.store.events_since(0) if e.kind == "mode.changed"]
    assert event.data["mode_note"] == center.mode_note() == "không có mô hình đám mây"


def test_a_failed_ledger_write_leaves_the_mode_unchanged(center, monkeypatch):
    def boom(*_a, **_k):
        raise OSError("disk")

    monkeypatch.setattr(center.ledger, "append", boom)
    with pytest.raises(OSError, match="disk"):
        center.modes.change(_req(M.OFFLINE, M.DEGRADED), CHI_HUY)
    assert center.mode_state.mode == M.OFFLINE
    assert not [e for e in center.store.events_since(0) if e.kind == "mode.changed"]


def test_concurrent_transitions_are_logged_in_the_order_they_happened(center):
    """A→B rồi B→C chạy đồng thời: nhật ký và sự kiện phải khớp thứ tự chuyển trạng thái thật."""
    for _ in range(20):
        c = CommandCenter(center.settings, use_configured_client=False)
        barrier = threading.Barrier(2)

        def a_to_b(c=c, barrier=barrier):
            barrier.wait()
            c.modes.change(_req(M.OFFLINE, M.DEGRADED), CHI_HUY)

        def b_to_c(c=c, barrier=barrier):
            barrier.wait()
            with contextlib.suppress(ModeConflictError):  # đến trước A→B: bị từ chối đúng
                c.modes.change(_req(M.DEGRADED, M.ONLINE), CHI_HUY)

        ts = [threading.Thread(target=a_to_b), threading.Thread(target=b_to_c)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        steps = [(e.payload["from_mode"], e.payload["to_mode"]) for e in c.ledger if e.action == "MODE:DOI"]
        events = [
            (e.data["from_mode"], e.data["mode"]) for e in c.store.events_since(0) if e.kind == "mode.changed"
        ]
        assert steps == events
        assert steps[0] == ("OFFLINE", "DEGRADED")


def test_demo_reset_keeps_the_runtime_mode_and_extract_records_still_name_it(settings):
    center = CommandCenter(
        settings.model_copy(update={"cap_status": "Exercise"}), use_configured_client=False
    )
    center.modes.change(_req(M.OFFLINE, M.DEGRADED), CHI_HUY)
    center.reset_demo(CHI_HUY)
    assert center.mode_state.mode == M.DEGRADED  # chế độ đã đổi không bị lập lại khi làm mới dữ liệu
    center.ingest(TEXT, Channel.WEB)
    assert [e.payload["mode"] for e in center.ledger if e.action == "EXTRACT"] == ["DEGRADED"]
