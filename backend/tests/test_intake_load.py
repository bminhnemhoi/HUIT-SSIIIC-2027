"""F05 T046 (SC-004, AC-F05-08): dồn tin, giết hẳn máy chủ giữa chừng, mở lại; không tin nào mất, không tin nào xử lý hai lần.

Máy chủ là một tiến trình con chạy đúng các phần của ứng dụng (``IntakeWorker`` và ``resume_interrupted``, kho SQLite, chỉ
bộ quy tắc như bản Chung kết), cộng thêm độ trễ giả của một mô hình chậm. Nó bị giết bằng ``Process.kill`` ngay sau khi trả
mã phiếu của một tin P1. Bản 6 tin chạy trong bộ mặc định; bản 50 tin chỉ chạy khi đặt ``CUUNAN_RUN_INTAKE_LOAD=1``.
"""

from __future__ import annotations

import asyncio
import json
import multiprocessing
import os
import threading
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass, field
from time import perf_counter, sleep
from typing import TYPE_CHECKING, Any

import pytest

from cuunan.domain.enums import Channel
from cuunan.intake.worker import IntakeWorker
from cuunan.service import CommandCenter
from cuunan.service.durable import RESTORE_ACTION
from tests.durable_tools import durable
from tests.test_center_flow import MSG_A, MSG_OTHER_P1

if TYPE_CHECKING:
    from collections.abc import Iterator
    from multiprocessing.connection import Connection
    from multiprocessing.process import BaseProcess

    from cuunan.config import Settings

_INTERVAL_S = 0.12


class SlowCenter(CommandCenter):
    delay_s = 0.0

    def step_extract(self, msg_id: str) -> dict[str, Any]:
        sleep(self.delay_s)
        return super().step_extract(msg_id)


def _serve(settings: Settings, delay_s: float, channel: Connection) -> None:
    SlowCenter.delay_s = delay_s
    center = SlowCenter(settings, use_configured_client=False)
    worker = IntakeWorker(center)
    for job in (center.resume_interrupted, lambda: asyncio.run(worker.run())):
        threading.Thread(target=job, daemon=True).start()
    channel.send("ready")
    while True:
        action, value = channel.recv()
        if action == "accept":
            receipt = center.accept(value, Channel.WEB)
            channel.send((receipt.msg_id, receipt.ticket_code))
        elif action == "done":
            with center.store.lock:
                channel.send(set(center.store.msg_to_incident))
        elif action == "status":
            channel.send(center.ticket_status(value)["status_vi"])
        else:
            worker.stop()
            center.close()
            channel.send("closed")
            return


def _ask(channel: Connection, action: str, value: str | None = None) -> Any:
    channel.send((action, value))
    assert channel.poll(30), f"tiến trình máy chủ không trả lời {action} trong 30 giây"
    return channel.recv()


@contextmanager
def _server(settings: Settings, delay_s: float) -> Iterator[tuple[Connection, BaseProcess]]:
    ctx = multiprocessing.get_context("spawn")
    client, child = ctx.Pipe()
    process = ctx.Process(target=_serve, args=(settings, delay_s, child), daemon=True)
    process.start()
    child.close()
    try:
        assert client.poll(90), "máy chủ không mở được trong 90 giây"
        assert client.recv() == "ready"
        yield client, process
    finally:
        if process.is_alive():
            process.kill()  # TerminateProcess hoặc SIGKILL: không finally, không atexit, không lần ghi nốt nào
        process.join(timeout=30)
        client.close()


@dataclass
class Burst:
    total: int
    receipts: list[tuple[str, str]] = field(default_factory=list)
    latencies: list[float] = field(default_factory=list)

    def text(self, seq: int) -> str:
        if seq == 0:
            return MSG_A
        if seq == self.total // 2 - 1:  # tin cuối trước lúc máy chủ bị giết
            return MSG_OTHER_P1
        return f"Nhà số {seq} thôn Phú Diễn, xã Hòa Đồng, nước vào nhà nửa mét, {seq % 5 + 1} người chờ xuồng"

    def send(self, channel: Connection, start: int, stop: int) -> None:
        first = perf_counter()
        for seq in range(start, stop):
            sleep(max(0.0, first + (seq - start) * _INTERVAL_S - perf_counter()))
            sent = perf_counter()
            self.receipts.append(_ask(channel, "accept", self.text(seq)))
            self.latencies.append(perf_counter() - sent)


def _wait_done(channel: Connection, wanted: set[str], timeout_s: float) -> set[str]:
    deadline = perf_counter() + timeout_s
    while not wanted <= (done := _ask(channel, "done")):
        assert perf_counter() < deadline, f"còn {len(wanted - done)} tin chưa xử lý sau {timeout_s:.0f} giây"
        sleep(0.05)
    return done


def _results(center: CommandCenter) -> Counter[str]:
    """Số kết quả trích xuất còn hiệu lực của mỗi tin: bỏ các bản ghi của thao tác bị cắt ngang mà kho không nhận."""
    undone: set[int] = set()
    for entry in center.ledger:
        if entry.action == RESTORE_ACTION and entry.payload["undone_entries"]:
            first = entry.payload["undone_from_seq"]
            undone.update(range(first, first + entry.payload["undone_entries"]))
    return Counter(
        e.payload["msg_id"] for e in center.ledger if e.action == "EXTRACT" and e.seq not in undone
    )


@pytest.mark.parametrize(
    ("total", "delay_s"),
    [
        (6, 0.4),
        pytest.param(
            50,
            float(os.environ.get("CUUNAN_INTAKE_MODEL_DELAY_S", "1.15")),
            marks=[
                pytest.mark.slow,
                pytest.mark.skipif(
                    os.environ.get("CUUNAN_RUN_INTAKE_LOAD") != "1", reason="đo tải theo quickstart F05 T046"
                ),
            ],
        ),
    ],
)
def test_burst_survives_a_killed_server(settings, total, delay_s):
    settings = durable(settings)
    half, burst = total // 2, Burst(total)

    with _server(settings, delay_s) as (first, process):
        started = perf_counter()
        burst.send(first, 0, 1)
        _wait_done(first, {burst.receipts[0][0]}, 30 + delay_s)
        burst.send(first, 1, half)
        process.kill()  # người gửi vừa nhận mã phiếu của tin P1, máy chủ chưa đọc tới tin đó
        killed = perf_counter()
        process.join(timeout=30)
        assert process.exitcode not in (None, 0)

    with _server(settings, delay_s) as (second, _):
        restart_s = perf_counter() - killed
        before = _ask(second, "done")
        p1_msg, p1_ticket = burst.receipts[half - 1]
        assert p1_msg not in before, "cần bị giết khi tin P1 còn chờ"
        assert _ask(second, "status", p1_ticket) == "Đã nhận"  # người báo tra mã cũ được ngay khi máy lên lại
        burst.send(second, half, total)
        last_receipt = perf_counter()
        accepted = [msg_id for msg_id, _ in burst.receipts]
        _wait_done(second, set(accepted), total * (delay_s + 1) + 30)
        drain_s = perf_counter() - last_receipt
        assert _ask(second, "close") == "closed"

    center = CommandCenter(settings, use_configured_client=False)
    try:
        results = _results(center)
        reports = Counter(m for inc in center.store.incidents.values() for m in inc.report_ids)
        report = {
            "accepted": len(accepted),
            "tickets": len({ticket for _, ticket in burst.receipts}),
            "ack_p95_ms": round(sorted(burst.latencies)[int(total * 0.95) - 1] * 1000, 1),
            "ack_max_ms": round(max(burst.latencies) * 1000, 1),
            "model_delay_s": delay_s,
            "done_before_kill": len(before),
            "restart_s": round(restart_s, 2),
            "resumed": half - len(before),
            "processed": len(results),
            "lost": len([m for m in accepted if m not in results]),
            "duplicates": sum(n - 1 for n in results.values()) + sum(n - 1 for n in reports.values()),
            "burst_s": round(last_receipt - started, 2),
            "drain_s": round(drain_s, 2),
            "ledger_valid": center.ledger.verify(),
        }
        print("SC-004", json.dumps(report))
        assert 0 < report["done_before_kill"] < half
        assert (report["tickets"], report["processed"]) == (total, total)
        assert (report["lost"], report["duplicates"]) == (0, 0)
        assert set(reports) == set(accepted)
        assert max(burst.latencies) <= 5
        assert report["ledger_valid"]
        for (
            msg_id,
            ticket,
        ) in burst.receipts:  # mọi người báo vẫn tra được sự vụ của chính tin mình bằng mã cũ
            assert center.store.tickets[ticket] == center.store.msg_to_incident[msg_id]
        for seq in (0, half - 1):  # P1 xử lý xong trước khi bị giết, và P1 còn nằm chờ lúc bị giết
            triage = center.incident(center.store.tickets[burst.receipts[seq][1]]).triage
            assert triage is not None
            assert triage.category.value == "P1"
    finally:
        center.close()
