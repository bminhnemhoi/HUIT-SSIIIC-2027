"""Nơi giữ điểm lưu của ba đồ thị LangGraph (F03 T016; data-model.md mục 3).

``memory`` cho kiểm thử và phát lại; ``sqlite`` cho máy trực: luồng đang dừng ở ``interrupt()`` chạy tiếp được sau khi tiến
trình khởi động lại. Trạng thái đồ thị chỉ mang mã (data-model.md mục 2), nên tệp không có văn bản tin hay số điện thoại.
"""

from __future__ import annotations

import logging
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver

log = logging.getLogger(__name__)


def open_checkpointer(
    backend: Literal["memory", "sqlite"], path: Path, *, sync: Literal["NORMAL", "FULL"] = "NORMAL"
) -> BaseCheckpointSaver[Any]:
    """Điểm lưu dùng chung cho ba đồ thị, phân biệt bằng mã luồng.

    Tệp hỏng không làm bàn trực không mở được: tệp được cất sang tên khác và bắt đầu tệp mới; mọi luồng đang chờ khi đó
    không còn điểm lưu, nên sự vụ của chúng vào hàng "Cần người xem" (FR-011, ``service/durable.py``).
    """
    if backend == "memory":
        return InMemorySaver()
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        return _open(path, sync)
    except sqlite3.DatabaseError as exc:
        if isinstance(exc, sqlite3.OperationalError):
            raise
        aside = path.with_name(f"{path.name}.hong-{datetime.now(UTC):%Y%m%dT%H%M%S%f}")
        log.error("tệp điểm lưu hỏng (%s): cất sang %s và mở tệp mới", exc, aside.name)
        path.replace(aside)
        for suffix in ("-wal", "-shm"):
            path.with_name(path.name + suffix).unlink(missing_ok=True)
        return _open(path, sync)


def _open(path: Path, sync: str) -> SqliteSaver:
    db = sqlite3.connect(path, check_same_thread=False)
    try:
        saver = SqliteSaver(db)
        saver.setup()
        db.execute("PRAGMA synchronous = FULL" if sync == "FULL" else "PRAGMA synchronous = NORMAL")
        db.execute("SELECT count(*) FROM checkpoints").fetchone()
        return saver
    except BaseException:
        db.close()
        raise


def clear_checkpoints(saver: BaseCheckpointSaver[Any]) -> BaseCheckpointSaver[Any]:
    """Phiên mới: không luồng nào của phiên cũ còn chạy tiếp được."""
    if not isinstance(saver, SqliteSaver):
        return InMemorySaver()
    with saver.cursor() as cur:
        cur.execute("DELETE FROM checkpoints")
        cur.execute("DELETE FROM writes")
    return saver


def close_checkpointer(saver: BaseCheckpointSaver[Any]) -> None:
    if isinstance(saver, SqliteSaver):
        saver.conn.close()
