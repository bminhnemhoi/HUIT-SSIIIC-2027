"""Kho dữ liệu (ADR-0005). Chỉ gói này nhập ``sqlite3`` hay trình điều khiển CSDL; mã nghiệp vụ gọi các hàm ``open_*``."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cuunan.store.memory import Event, MemoryStore, StreamBatch, new_boot_id

if TYPE_CHECKING:
    from cuunan.config import Settings
    from cuunan.nlp.normalize import PiiVault

__all__ = ["Event", "MemoryStore", "StreamBatch", "new_boot_id", "open_store", "open_vault"]

STORE_FILE = "store.sqlite"
VAULT_FILE = "vault.sqlite"
CHECKPOINT_FILE = "checkpoints.sqlite"


def open_store(settings: Settings) -> MemoryStore:
    """Kho theo ``CUUNAN_STORE_BACKEND``: ``memory`` (mất khi tắt) hoặc ``sqlite`` (``<state_dir>/store.sqlite``)."""
    if settings.store_backend == "memory":
        return MemoryStore()
    from cuunan.store.sqlite import SqliteStore

    return SqliteStore(settings.state_dir / STORE_FILE, sync=settings.ledger_sync)


def open_vault(settings: Settings, *, wipe: bool = False, contact_key: bytes | None = None) -> PiiVault:
    """Kho dữ liệu cá nhân, đi cùng loại với kho chính. ``wipe``: phiên mới, xóa dữ liệu của phiên trước.

    ``contact_key``: khóa HMAC của mã liên lạc (F05, ``Settings.load_contact_key``); cùng khóa thì cùng số ra cùng mã qua
    các lần khởi động, nên kho bền tra lại được mã đã lưu."""
    from cuunan.nlp.normalize import PiiVault

    salt = settings.ledger_salt.get_secret_value().encode() or None
    if settings.store_backend == "memory":
        return PiiVault(salt=salt, contact_key=contact_key)
    from cuunan.store.vault import SqliteVault

    return SqliteVault(
        settings.state_dir / VAULT_FILE, salt, wipe=wipe, sync=settings.ledger_sync, contact_key=contact_key
    )
