"""Niêm phong trường nhạy cảm của sổ ghi kênh bằng khóa của máy (F05; rà soát vòng 8, phát hiện 1).

Dự án chưa có thư viện mã hóa đã duyệt (cần Vai A duyệt như Q5), nên dùng cấu trúc chuẩn chỉ với thư viện chuẩn:
mã dòng với HMAC-SHA256 làm hàm giả ngẫu nhiên ở chế độ đếm (khối i = HMAC(k_enc, nonce ‖ i)), nonce 16 byte ngẫu nhiên
mỗi lần, rồi ký HMAC-SHA256 trên nonce ‖ bản mã (encrypt-then-MAC, so sánh hằng thời gian). Hai khóa con tách từ khóa
máy bằng HMAC với nhãn riêng. Khi có thư viện được duyệt, thay bằng AES-GCM; tiền tố ``v1:`` để đổi phiên bản.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from typing import Any

_VERSION = "v1:"
_NONCE = 16
_TAG = 32


class SealError(ValueError):
    """Bản niêm phong hỏng, bị sửa, hay khóa máy đã đổi."""


def _subkeys(key: bytes) -> tuple[bytes, bytes]:
    if not key:
        raise SealError("thiếu khóa máy")
    enc = hmac.new(key, b"cuunan/channel-journal/enc/v1", hashlib.sha256).digest()
    mac = hmac.new(key, b"cuunan/channel-journal/mac/v1", hashlib.sha256).digest()
    return enc, mac


def _keystream(enc: bytes, nonce: bytes, length: int) -> bytes:
    blocks = bytearray()
    counter = 0
    while len(blocks) < length:
        blocks += hmac.new(enc, nonce + counter.to_bytes(8, "big"), hashlib.sha256).digest()
        counter += 1
    return bytes(blocks[:length])


def seal(key: bytes, value: Any) -> str:
    enc, mac = _subkeys(key)
    plain = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    nonce = secrets.token_bytes(_NONCE)
    cipher = bytes(a ^ b for a, b in zip(plain, _keystream(enc, nonce, len(plain)), strict=True))
    tag = hmac.new(mac, nonce + cipher, hashlib.sha256).digest()
    return _VERSION + base64.urlsafe_b64encode(nonce + cipher + tag).decode("ascii")


def unseal(key: bytes, token: str) -> Any:
    enc, mac = _subkeys(key)
    if not isinstance(token, str) or not token.startswith(_VERSION):
        raise SealError("không phải bản niêm phong v1")
    try:
        raw = base64.urlsafe_b64decode(token[len(_VERSION) :].encode("ascii"))
    except ValueError:
        raise SealError("bản niêm phong hỏng") from None
    if len(raw) < _NONCE + _TAG:
        raise SealError("bản niêm phong hỏng")
    nonce, cipher, tag = raw[:_NONCE], raw[_NONCE:-_TAG], raw[-_TAG:]
    if not hmac.compare_digest(tag, hmac.new(mac, nonce + cipher, hashlib.sha256).digest()):
        raise SealError("bản niêm phong bị sửa hoặc khóa máy đã đổi")
    plain = bytes(a ^ b for a, b in zip(cipher, _keystream(enc, nonce, len(cipher)), strict=True))
    return json.loads(plain.decode("utf-8"))
