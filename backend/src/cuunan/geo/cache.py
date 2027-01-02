"""Bộ đệm kết quả dịch vụ bản đồ, chỉ dùng lúc chạy (``backend/.state/``, không commit).

* Khóa = sha256("loại|nhà cung cấp|truy vấn đã chuẩn hóa"): không chứa truy vấn thô, không chứa khóa API.
* Mỗi mục có ``fetched_at``; quá ``ttl_h`` giờ thì coi như không có (``ttl_h=0`` = tắt bộ đệm).
* Ghi nguyên tử: ghi file tạm cùng thư mục rồi ``os.replace``; an toàn luồng bằng một khóa.
* Ghi file NGOÀI khóa dữ liệu: ``get()`` không phải chờ tuần tự hóa (cả nghìn mục ma trận). Nhiều lượt
  ghi dồn dập thì gộp: lượt nào cầm khóa ghi cũng ghi bản mới nhất, lượt đến sau mà bản đó đã được ghi
  thì bỏ qua. Trên Windows, ``os.replace`` có thể vướng PermissionError khi trình quét virus/chỉ mục
  đang mở file: thử lại vài lần với thời gian chờ tăng dần.
* Kết quả lấy ra được gắn nhãn ``source="cached"`` (bất biến 7).
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import tempfile
import threading
import time
import unicodedata
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)
FORMAT_VERSION = 1
REPLACE_RETRY_DELAYS_S = (0.01, 0.03, 0.1, 0.25)  # tổng < 0,4 s rồi bỏ, lượt ghi sau sẽ ghi lại


def normalize_query(query: str) -> str:
    """Giữ dấu (\"Mỹ Hòa\" khác \"Mỹ Hóa\"), chỉ chuẩn NFC + chữ thường + gộp khoảng trắng."""
    return " ".join(unicodedata.normalize("NFC", query).lower().split())


def _mark_cached(payload: Any) -> Any:
    if isinstance(payload, dict):
        return {**payload, "source": "cached"} if "source" in payload else payload
    if isinstance(payload, list):
        return [_mark_cached(x) for x in payload]
    return payload


class GeoCache:
    def __init__(self, path: Path | None, ttl_h: float, clock: Callable[[], datetime] | None = None) -> None:
        self._path = path
        self._ttl = timedelta(hours=max(ttl_h, 0.0))
        self._clock = clock or (lambda: datetime.now(UTC))
        self._lock = threading.Lock()  # giữ ``_data`` (ngắn)
        self._write_lock = threading.Lock()  # giữ file (có thể lâu): không bao giờ lồng trong ``_lock``
        self._data: dict[str, dict[str, Any]] = self._load()
        self._version = 0  # tăng mỗi lần ``_data`` đổi
        self._written = 0  # phiên bản đã nằm trên đĩa

    @staticmethod
    def key(kind: str, provider: str, query: str) -> str:
        return hashlib.sha256(f"{kind}|{provider}|{normalize_query(query)}".encode()).hexdigest()

    def _load(self) -> dict[str, dict[str, Any]]:
        if self._path is None or not self._path.exists():
            return {}
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            entries = raw.get("entries") if isinstance(raw, dict) else None
            if not isinstance(entries, dict):
                raise ValueError("sai định dạng")
            return {
                k: v
                for k, v in entries.items()
                if isinstance(v, dict) and "fetched_at" in v and "payload" in v
            }
        except (OSError, ValueError) as exc:  # hỏng thì bỏ, không làm sập dịch vụ
            log.warning("bỏ qua bộ đệm địa danh không đọc được (%s)", type(exc).__name__)
            return {}

    def _fresh(self, entry: dict[str, Any], now: datetime) -> bool:
        try:
            fetched = datetime.fromisoformat(str(entry["fetched_at"]))
        except (KeyError, ValueError):
            return False
        if fetched.tzinfo is None:
            fetched = fetched.replace(tzinfo=UTC)
        return self._ttl > timedelta(0) and now - fetched <= self._ttl

    def get(self, key: str) -> Any | None:
        with self._lock:
            entry = self._data.get(key)
            if entry is None or not self._fresh(entry, self._clock()):
                return None
            return _mark_cached(entry["payload"])

    def put(self, key: str, payload: Any) -> None:
        self.put_many({key: payload})

    def put_many(self, items: dict[str, Any]) -> None:
        """Ghi nhiều mục với MỘT lần ghi file (ma trận có hàng trăm cặp điểm)."""
        if self._ttl <= timedelta(0) or not items:
            return  # bộ đệm tắt hoặc không có gì để ghi
        with self._lock:
            now = self._clock()
            self._data = {k: v for k, v in self._data.items() if self._fresh(v, now)}
            stamp = now.isoformat()
            for key, payload in items.items():
                self._data[key] = {"fetched_at": stamp, "payload": payload}
            self._version += 1
        self._flush()

    def _flush(self) -> None:
        """Ghi bản mới nhất ra đĩa, ngoài ``_lock``. Bản đã có người ghi rồi thì thôi."""
        if self._path is None:
            return
        with self._write_lock:
            with self._lock:
                if self._version <= self._written:
                    return  # lượt ghi trước (cầm khóa ghi trước) đã ghi bản này hoặc mới hơn
                version = self._version
                snapshot = dict(self._data)  # các mục không bị sửa tại chỗ: sao nông là đủ
            if self._write(snapshot):
                self._written = version

    def _write(self, entries: dict[str, dict[str, Any]]) -> bool:
        assert self._path is not None
        path = self._path
        tmp_name: str | None = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump({"version": FORMAT_VERSION, "entries": entries}, fh, ensure_ascii=False)
            self._replace(tmp_name, path)
            tmp_name = None
            return True
        except OSError as exc:
            log.warning("không ghi được bộ đệm địa danh (%s)", type(exc).__name__)
            return False
        finally:
            if tmp_name is not None:
                Path(tmp_name).unlink(missing_ok=True)

    @staticmethod
    def _replace(src: str, dst: Path) -> None:
        for delay in REPLACE_RETRY_DELAYS_S:
            try:
                os.replace(src, dst)
                return
            except PermissionError:  # Windows: file đích đang bị tiến trình khác mở
                time.sleep(delay)
        os.replace(src, dst)

    def __len__(self) -> int:
        with self._lock:
            now = self._clock()
            return sum(1 for v in self._data.values() if self._fresh(v, now))
