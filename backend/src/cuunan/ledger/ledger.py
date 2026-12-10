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
from cuunan.ledger.redact import redact_payload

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
            draft = DecisionLogEntry(
                seq=len(self._entries),
                at=at or datetime.now(UTC),
                actor_kind=actor_kind,
                actor_id=actor_id,
                action=action,
                incident_id=incident_id,
                # che SĐT, tên trong chữ tự do TRƯỚC khi băm (AC-F02-09); bản ghi luôn được ghi
                payload=redact_payload(payload or {}),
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
