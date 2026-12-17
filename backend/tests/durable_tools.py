"""Công cụ chung của các kiểm thử lưu bền (F03 US3): cấu hình bền trong thư mục tạm, tắt ngang, chụp và so kho."""

from __future__ import annotations

from typing import Any

from cuunan.config import Settings
from cuunan.service import CommandCenter
from cuunan.store.checkpoints import close_checkpointer
from cuunan.store.sqlite import SqliteStore

DURABLE = {"store_backend": "sqlite", "checkpoint_backend": "sqlite", "persist_ledger": True}


def durable(settings: Settings, **update: Any) -> Settings:
    return Settings.model_validate({**settings.model_dump(), **DURABLE, **update})


def kill(center: CommandCenter) -> None:
    """Như khi tiến trình bị tắt ngang: không lần ghi nốt nào, chỉ nhả các tệp (hệ điều hành làm việc đó thay)."""
    assert isinstance(center.store, SqliteStore)
    center.store.close(commit=False)
    center.vault.close()
    close_checkpointer(center.checkpointer)
    center.ledger.close()


def snapshot(center: CommandCenter) -> dict[str, dict[Any, Any]]:
    """Mọi phần của kho bền ở dạng JSON, trừ "session" (mã phiên và chỗ nhật ký đổi sau mỗi lần khởi động)."""
    store = center.store
    assert isinstance(store, SqliteStore)
    return {
        name: {key: part._type.dump_python(value, mode="json") for key, value in part.live().items()}
        for name, part in store._parts.items()
        if name != "session"
    }
