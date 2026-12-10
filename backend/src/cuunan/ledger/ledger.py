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
            # che SĐT, tên trong chữ tự do TRƯỚC khi băm (AC-F02-09); mọi dòng đi qua đây, kể cả dòng khép chuỗi và dòng
            # mở chuỗi mới khi xoay (POL-011). Bản ghi luôn được ghi.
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

    def rotate(
        self,
        archive: Path,
        *,
        actor_kind: ActorKind,
        actor_id: str,
        action: str,
        payload: dict[str, Any] | None = None,
        at: datetime | None = None,
        closing: dict[str, Any] | None = None,
    ) -> DecisionLogEntry:
        """Cất chuỗi hiện tại vào ``archive`` và mở chuỗi mới; không sửa hay xóa dòng nào.

        Tệp đang dùng được chuyển nguyên vẹn sang ``archive``; nhật ký chỉ nằm trong bộ nhớ thì được ghi ra đó. Dòng
        đầu của chuỗi mới (``action``) ghi băm cuối, số dòng và tên tệp của chuỗi cũ, nên hai chuỗi nối được với
        nhau và mỗi chuỗi tự kiểm được bằng ``verify()``. Không bao giờ ghi đè một tệp lưu trữ đã có.

        ``closing`` (các tham số của ``append``, ví dụ dòng ``DEMO_RESET``) là dòng cuối của chuỗi cũ. Nó chỉ được ghi
        sau khi tệp đã chuyển được, và ghi thẳng vào tệp lưu trữ: chuyển tệp lỗi (Windows: tệp đang bị chương trình
        khác mở) thì ném lỗi và chuỗi đang dùng không đổi, không có dòng khép chuỗi cho một lần xoay chưa xảy ra.
        """
        with self._lock:
            if archive.exists():
                raise FileExistsError(archive)
            archive.parent.mkdir(parents=True, exist_ok=True)
            live = self._path
            if live is not None and live.exists():
                live.replace(archive)  # bước có thể lỗi đi trước mọi dòng mới
                if closing is not None:
                    self._path = archive
                    try:
                        self._append_closing(closing)
                    except BaseException:
                        archive.replace(live)  # trả tệp về chỗ cũ; chuỗi đang dùng như trước khi gọi
                        raise
                    finally:
                        self._path = live
            else:
                n = len(self._entries)
                self._path = None  # dòng khép chuỗi chỉ thuộc tệp lưu trữ
                try:
                    if closing is not None:
                        self._append_closing(closing)
                    with archive.open("x", encoding="utf-8") as fh:
                        fh.writelines(e.model_dump_json() + "\n" for e in self._entries)
                except BaseException:
                    del self._entries[n:]  # chưa cất được: bỏ dòng khép chuỗi, chuỗi đang dùng như trước
                    raise
                finally:
                    self._path = live
            closed = {
                "previous_head": self.head,
                "previous_entries": len(self._entries),
                "archive": archive.name,
            }
            self._entries = []
            return self._append(actor_kind, actor_id, action, None, {**(payload or {}), **closed}, None, at)

    def _append_closing(self, closing: dict[str, Any]) -> None:
        n = len(self._entries)
        try:
            self._append(
                closing["actor_kind"],
                closing["actor_id"],
                closing["action"],
                closing.get("incident_id"),
                closing.get("payload"),
                closing.get("model_version"),
                closing.get("at"),
            )
        except BaseException:
            del self._entries[n:]  # dòng đã vào bộ nhớ mà chưa ghi được ra tệp
            raise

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
