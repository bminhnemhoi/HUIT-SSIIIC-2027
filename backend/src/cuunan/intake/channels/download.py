"""Tải tệp đính kèm của kênh có giới hạn (F05; rà soát vòng 7, phát hiện 3 và rà soát bảo mật).

Không giải nén (xin ``identity``, đọc ``iter_raw``; máy chủ vẫn nén thì từ chối), chặn cỡ TRƯỚC khi nối thêm, hạn tổng
cho cả lần tải. Đọc tối đa một byte quá giới hạn kho: kho từ chối tệp và ghi ``MSG:ATTACHMENT_REJECTED``.
"""

from __future__ import annotations

import time
from typing import Any

from cuunan.intake.channels.attachments import MAX_ATTACHMENT_BYTES

DOWNLOAD_CAP = MAX_ATTACHMENT_BYTES + 1
DOWNLOAD_DEADLINE_S = 60.0


def stream_capped(
    client: Any, url: str, *, cap: int = DOWNLOAD_CAP, deadline_s: float = DOWNLOAD_DEADLINE_S
) -> bytes:
    """Tải ``url`` bằng ``client`` (``httpx.Client``). Lỗi: ``ConnectionError`` chỉ mang tên loại lỗi, không mang URL."""
    import httpx

    deadline = time.monotonic() + deadline_s
    data = bytearray()
    try:
        with client.stream("GET", url, headers={"Accept-Encoding": "identity"}) as response:
            response.raise_for_status()
            if response.headers.get("content-encoding", "identity").lower() not in {"", "identity"}:
                raise ConnectionError("tải tệp: máy chủ trả nội dung nén")
            for chunk in response.iter_raw():
                if time.monotonic() > deadline:
                    raise ConnectionError("tải tệp: quá thời gian")
                data += chunk[: cap - len(data)]
                if len(data) >= cap:
                    break
    except httpx.HTTPError as exc:
        raise ConnectionError(f"tải tệp: {type(exc).__name__}") from None
    return bytes(data)
