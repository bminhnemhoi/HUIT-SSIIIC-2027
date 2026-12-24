"""Ảnh đính kèm trong kịch bản phát lại (F21 T040, AC-F21-18).

Tệp ảnh nằm trong thư mục kịch bản và dòng tin khai ``uri`` tương đối kèm ``sha256`` thì thành ảnh thật của tin. Đường
dẫn giữ chỗ ``synthetic://`` không có tệp, định vị, video và ghi âm được bỏ qua như trước.

Khai sai (thiếu tệp, sai băm, trỏ ra ngoài thư mục) thì dừng cả kịch bản, không bỏ qua: phát ca tính mạng mà thiếu ảnh
sẽ cho chỉ số "bị hạ mức vì ảnh" bằng 0 giả.
"""

from __future__ import annotations

import base64
import hashlib
from pathlib import Path
from typing import Any

from cuunan.service.images import ImageUpload

PLACEHOLDER = "synthetic://"
_MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def row_images(folder: Path, row: dict[str, Any]) -> tuple[ImageUpload, ...]:
    """Các ảnh có tệp thật của một dòng ``messages.jsonl``, theo thứ tự khai."""
    out = []
    for item in row.get("attachments") or []:
        if not isinstance(item, dict) or item.get("kind") != "image":
            continue
        uri = str(item.get("uri") or "")
        if not uri.startswith(PLACEHOLDER):
            out.append(_read(folder, uri, item.get("sha256"), str(row.get("msg_id"))))
    return tuple(out)


def _read(folder: Path, uri: str, digest: object, msg_id: str) -> ImageUpload:
    path = (folder / uri).resolve()
    if not path.is_relative_to(folder.resolve()) or not path.is_file():
        raise ValueError(f"{msg_id}: không thấy ảnh '{uri}' trong thư mục kịch bản")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"{msg_id}: ảnh '{uri}' không khớp sha256 đã khai")
    mime = _MIME.get(path.suffix.lower(), "application/octet-stream")
    return ImageUpload(mime, base64.b64encode(data).decode("ascii"))
