"""Đo F05 SC-004 bằng hai tiến trình nối tiếp, cùng thư mục trạng thái."""

from __future__ import annotations

import json
import multiprocessing
import os
import threading
from collections import Counter
from contextlib import contextmanager
from time import perf_counter, sleep
from typing import TYPE_CHECKING

import pytest

from cuunan.domain.enums import Channel
from cuunan.ledger import DecisionLedger
from cuunan.service import CommandCenter
from tests.test_center_flow import MSG_A
from tests.test_intake_concurrency import FIELDS

if TYPE_CHECKING:
    from collections.abc import Iterator
    from multiprocessing.connection import Connection

    from cuunan.config import Settings
    from cuunan.extraction import LlmFields

_TOTAL = 50
_HALF = _TOTAL // 2
_INTERVAL_S = 0.12
_MODEL_DELAY_S = 1.15


class RestartLostReportsError(AssertionError):
    """SC-004 chưa đạt vì hàng đợi chưa phục hồi qua lần khởi động lại."""


class SlowModel:
    provider = "ollama"
    cloud = False

    @staticmethod
    def model_for(large: bool) -> str:
        return "synthetic-load"

    @staticmethod
    def extract(text: str, *, large: bool = False) -> LlmFields:
        sleep(_MODEL_DELAY_S)
        return FIELDS


def _serve(settings: Settings, channel: Connection) -> None:
    center = CommandCenter(settings, client=SlowModel())
    active = threading.Event()
    completed: list[str] = []
    worker_errors: list[str] = []

    def work() -> None:
        while True:
            try:
                active.set()
                result = center.run_once()
            except Exception as exc:
                worker_errors.append(type(exc).__name__)
                return
            if result is None:
                active.clear()
                sleep(0.015)
            else:
                with center.store.lock:
                    completed.append(result.msg_id)
                    active.clear()

    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    channel.send("ready")
    while True:
        action, seq = channel.recv()
        if action == "accept":
            receipt = center.accept(f"{MSG_A} Bản tin tổng hợp thứ {seq:02d}.", Channel.WEB)
            channel.send((receipt.msg_id, receipt.ticket_code))
        elif action == "snapshot":
            with center.store.lock:
                busy = bool(center._intake_pending) or active.is_set()
                channel.send((list(completed), list(worker_errors), busy))


def _receive(channel: Connection):
    assert channel.poll(15), "tiến trình tiếp nhận không phản hồi trong 15 giây"
    return channel.recv()


@contextmanager
def _server(settings: Settings) -> Iterator[Connection]:
    ctx = multiprocessing.get_context("spawn")
    client, child = ctx.Pipe()
    process = ctx.Process(target=_serve, args=(settings, child))
    process.start()
    child.close()
    try:
        assert _receive(client) == "ready"
        yield client
    finally:
        # Tiến trình đầu bị dừng khi còn việc. Tiến trình cuối đã cạn hàng đợi trước lúc dọn.
        if process.is_alive():
            process.terminate()
        process.join(timeout=10)
        client.close()
        assert not process.is_alive(), "không dọn được tiến trình kiểm thử"
        process.close()


def _submit(
    channel: Connection, start: int, stop: int, receipts: list[tuple[str, str]], latencies: list[float]
) -> float:
    first_send = perf_counter()
    for seq in range(start, stop):
        sleep(max(0, first_send + (seq - start) * _INTERVAL_S - perf_counter()))
        sent = perf_counter()
        channel.send(("accept", seq))
        receipts.append(_receive(channel))
        latencies.append(perf_counter() - sent)
    return perf_counter()


def _snapshot(channel: Connection) -> tuple[list[str], bool]:
    channel.send(("snapshot", None))
    completed, errors, busy = _receive(channel)
    assert not errors, f"lỗi tiến trình nền: {errors}"
    return completed, busy


@pytest.mark.skipif(
    os.environ.get("CUUNAN_RUN_INTAKE_LOAD") != "1", reason="đo tải SC-004 theo quickstart F05"
)
@pytest.mark.xfail(
    strict=False,
    raises=RestartLostReportsError,
    reason="chờ T021 hàng đợi bền",
)
def test_burst_intake_survives_one_restart(settings):
    settings = settings.model_copy(update={"persist_ledger": True})
    ledger_path = settings.state_dir / "ledger.jsonl"
    receipts: list[tuple[str, str]] = []
    latencies: list[float] = []

    with _server(settings) as first:
        started = perf_counter()
        _submit(first, 0, _HALF, receipts, latencies)
        done_before_stop, busy = _snapshot(first)
        assert busy
        assert 0 < len(done_before_stop) < _HALF, "cần khởi động lại khi còn tin chưa xử lý"
        restarting = perf_counter()

    with _server(settings) as second:
        restart_s = perf_counter() - restarting
        last_receipt = _submit(second, _HALF, _TOTAL, receipts, latencies)
        deadline = last_receipt + _TOTAL * (_MODEL_DELAY_S + 0.5)
        done_second, busy = _snapshot(second)
        while (len(done_second) < _HALF or busy) and perf_counter() < deadline:
            sleep(0.1)
            done_second, busy = _snapshot(second)
        assert not busy, "hàng đợi không cạn trong thời gian chờ"
        drain_s = perf_counter() - last_receipt

    ledger = DecisionLedger(ledger_path)
    accepted = [msg_id for msg_id, _ in receipts]
    recorded = [e.payload["msg_id"] for e in ledger if e.action == "MSG:RECEIVED"]
    extracted = [e for e in ledger if e.action == "EXTRACT"]
    written = [e.payload["msg_id"] for e in extracted]
    written_counts = Counter(written)
    lost = [msg_id for msg_id in accepted if not written_counts[msg_id]]
    recovered = len(set(accepted[:_HALF]) & set(done_second))
    burst_s = last_receipt - started
    report = {
        "accepted": len(receipts),
        "within_5s": sum(latency <= 5 for latency in latencies),
        "ack_p95_ms": round(sorted(latencies)[47] * 1000, 2),
        "ack_max_ms": round(max(latencies) * 1000, 2),
        "burst_s": round(burst_s, 3),
        "restart_s": round(restart_s, 3),
        "written_before_restart": len(written) - len(done_second),
        "written_after_restart": len(done_second),
        "recovered_from_first_batch": recovered,
        "lost": len(lost),
        "duplicates": sum(count - 1 for count in written_counts.values()),
        "written_in_receipt_order": written == [msg_id for msg_id in accepted if written_counts[msg_id]],
        "drain_after_last_receipt_s": round(drain_s, 3),
        "total_s": round(last_receipt - started + drain_s, 3),
        "ledger_valid": ledger.verify(),
    }
    print("SC-004", json.dumps(report, sort_keys=True))

    assert len(receipts) == len({ticket for _, ticket in receipts}) == _TOTAL
    assert burst_s <= 10
    assert report["within_5s"] == _TOTAL
    assert recorded == accepted
    assert report["written_in_receipt_order"]
    assert report["ledger_valid"]
    assert all(entry.payload["source"] == "live" for entry in extracted)
    assert done_before_stop == written[: len(done_before_stop)]
    assert done_second[-_HALF:] == accepted[_HALF:]
    if lost:
        raise RestartLostReportsError(f"{len(lost)}/{_TOTAL} tin chưa được ghi sau lần khởi động lại")
