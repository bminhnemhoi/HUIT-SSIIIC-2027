"""Gọi nguồn ngoài có kiểm soát: chỉ https tới máy chủ đã khai, có thời gian chờ, giới hạn dung lượng và công tắc chế độ.

Yêu cầu chỉ mang khung bản đồ đã nới; không có tọa độ sự vụ, tên hệ thống hay dữ liệu người dân.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable, Mapping
from typing import Any

import httpx

ALLOWED_HOSTS = frozenset(
    {
        "stac.eodc.eu",
        "data.eodc.eu",
        "api.open-meteo.com",
        "flood-api.open-meteo.com",
        "www.gdacs.org",
    }
)
Transport = httpx.BaseTransport  # mọi lời gọi mạng của lớp thiên tai chỉ đi qua tệp này
JSON_MAX = 8 * 1024 * 1024


class SourceError(RuntimeError):
    """Nguồn lỗi. Thông báo không kèm URL."""


class Fetcher:
    def __init__(
        self,
        *,
        allowed: Callable[[], bool],
        timeout_s: float = 20.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._allowed = allowed
        self._http = httpx.Client(
            timeout=timeout_s,
            transport=transport,
            follow_redirects=False,
            headers={"User-Agent": "hazard-client/0.1"},
        )
        self._lock = threading.Lock()
        self.requests = 0
        self.bytes = 0

    def close(self) -> None:
        self._http.close()

    def get(
        self,
        url: str,
        *,
        max_bytes: int,
        params: Mapping[str, str] | None = None,
        byte_range: tuple[int, int] | None = None,
    ) -> bytes:
        """Tải tối đa ``max_bytes``. ``byte_range``: chỉ lấy các byte [đầu, cuối) của tệp (HTTP Range)."""
        target = httpx.URL(url)
        if target.scheme != "https" or target.host not in ALLOWED_HOSTS:
            raise SourceError("địa chỉ tải không thuộc nguồn đã khai")
        if not self._allowed():  # chế độ có thể vừa đổi sang OFFLINE giữa một lượt tải nhiều tệp
            raise SourceError("chế độ hiện tại không cho gọi mạng")
        headers = {"Range": f"bytes={byte_range[0]}-{byte_range[1] - 1}"} if byte_range else {}
        ok = {206} if byte_range else {200}
        out = bytearray()
        try:
            with self._http.stream("GET", target, params=params, headers=headers) as resp:
                if resp.status_code not in ok:
                    raise SourceError(f"nguồn trả HTTP {resp.status_code}")
                for chunk in resp.iter_bytes():
                    out += chunk
                    if len(out) > max_bytes:
                        raise SourceError("dữ liệu nguồn vượt giới hạn dung lượng")
        except httpx.HTTPError as exc:
            raise SourceError(f"không tải được từ nguồn ({type(exc).__name__})") from None
        with self._lock:
            self.requests += 1
            self.bytes += len(out)
        return bytes(out)

    def get_json(self, url: str, params: Mapping[str, str]) -> Any:
        body = self.get(url, params=params, max_bytes=JSON_MAX)
        try:
            return json.loads(body)
        except ValueError:
            raise SourceError("nguồn trả dữ liệu không đọc được") from None
