"""Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm SHA-256 (tầng L5, bất biến I7).

Mỗi dòng chứa băm của dòng trước, nên mọi lần sửa hoặc xóa đều làm đứt chuỗi và bị
``verify()`` phát hiện. Khác với chữ ký HMAC rút gọn dùng khóa mặc định, cách này không
cần bí mật để kiểm tra và ghi đủ: ai làm gì, với phiên bản quy tắc/mô hình nào.
"""

from __future__ import annotations

import hashlib
import json
import threading
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cuunan import RULESET_VERSION
from cuunan.domain.enums import ActorKind
from cuunan.domain.models import DecisionLogEntry

GENESIS = "0" * 64


def _canonical(data: dict[str, Any]) -> bytes:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str).encode()


def _digest(entry_without_hash: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical(entry_without_hash)).hexdigest()


class LedgerIntegrityError(RuntimeError):
    pass


class DecisionLedger:
    """Nhật ký trong bộ nhớ, tùy chọn ghi kèm ra file JSONL để giữ qua các lần chạy."""

    def __init__(self, path: Path | None = None) -> None:
        self._entries: list[DecisionLogEntry] = []
        self._lock = threading.Lock()
        self._path = path
        if path is not None and path.exists():
            with path.open(encoding="utf-8") as fh:
                for line in fh:
                    if line.strip():
                        self._entries.append(DecisionLogEntry.model_validate_json(line))
            self.verify()

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self) -> Iterator[DecisionLogEntry]:
        return iter(list(self._entries))

    @property
    def head(self) -> str:
        return self._entries[-1].hash if self._entries else GENESIS

    def append(
        self,
        *,
        actor_kind: ActorKind,
        actor_id: str,
        action: str,
        incident_id: str | None = None,
        payload: dict[str, Any] | None = None,
        model_version: str | None = None,
        at: datetime | None = None,
    ) -> DecisionLogEntry:
        with self._lock:
            return self._append(actor_kind, actor_id, action, incident_id, payload, model_version, at)

    def _append(
        self,
        actor_kind: ActorKind,
        actor_id: str,
        action: str,
        incident_id: str | None,
        payload: dict[str, Any] | None,
        model_version: str | None,
        at: datetime | None,
    ) -> DecisionLogEntry:
        """Ghi một dòng; bên gọi đang giữ ``_lock``."""
        draft = DecisionLogEntry(
            seq=len(self._entries),
            at=at or datetime.now(UTC),
            actor_kind=actor_kind,
            actor_id=actor_id,
            action=action,
            incident_id=incident_id,
            payload=payload or {},
            ruleset_version=RULESET_VERSION,
            model_version=model_version,
            prev_hash=self.head,
            hash="",
        )
        # Băm đúng dạng JSON sẽ được lưu, để verify() tính lại ra cùng kết quả.
        digest = _digest(draft.model_dump(mode="json", exclude={"hash"}))
        entry = draft.model_copy(update={"hash": digest})
        self._entries.append(entry)
        if self._path is not None:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._path.open("a", encoding="utf-8") as fh:
                fh.write(entry.model_dump_json() + "\n")
        return entry

    def rotate(
        self,
        archive: Path,
        *,
        actor_kind: ActorKind,
        actor_id: str,
        action: str,
        payload: dict[str, Any] | None = None,
        at: datetime | None = None,
    ) -> DecisionLogEntry:
        """Cất chuỗi hiện tại vào ``archive`` và mở chuỗi mới; không sửa hay xóa dòng nào.

        Tệp đang dùng được chuyển nguyên vẹn sang ``archive``; nhật ký chỉ nằm trong bộ nhớ thì được ghi ra đó. Dòng
        đầu của chuỗi mới (``action``) ghi băm cuối, số dòng và tên tệp của chuỗi cũ, nên hai chuỗi nối được với
        nhau và mỗi chuỗi tự kiểm được bằng ``verify()``. Không bao giờ ghi đè một tệp lưu trữ đã có.
        """
        with self._lock:
            if archive.exists():
                raise FileExistsError(archive)
            archive.parent.mkdir(parents=True, exist_ok=True)
            if self._path is not None and self._path.exists():
                self._path.replace(archive)
            else:
                with archive.open("x", encoding="utf-8") as fh:
                    fh.writelines(e.model_dump_json() + "\n" for e in self._entries)
            closed = {
                "previous_head": self.head,
                "previous_entries": len(self._entries),
                "archive": archive.name,
            }
            self._entries = []
            return self._append(actor_kind, actor_id, action, None, {**(payload or {}), **closed}, None, at)

    def verify(self) -> bool:
        """Kiểm tra toàn chuỗi; ném LedgerIntegrityError ở dòng đầu tiên bị sửa."""
        prev = GENESIS
        for i, e in enumerate(self._entries):
            body = e.model_dump(mode="json", exclude={"hash"})
            if e.seq != i or e.prev_hash != prev or _digest(body) != e.hash:
                raise LedgerIntegrityError(f"chuỗi băm đứt tại dòng {i} ({e.action})")
            prev = e.hash
        return True

    def for_incident(self, incident_id: str) -> list[DecisionLogEntry]:
        return [e for e in self._entries if e.incident_id == incident_id]
