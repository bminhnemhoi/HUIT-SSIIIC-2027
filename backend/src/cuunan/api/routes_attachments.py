"""Tải ảnh lên trước khi gửi tin (F05 T038, ``specs/005-multichannel-intake/contracts/intake-http.md`` mục 2).

Điểm công khai như ``POST /api/messages``: form người dân tải từng ảnh ngay khi chọn, rồi gửi tin kèm mã. Thân yêu cầu là
chính tệp ảnh (như tin thoại của F20), không phải multipart. Tin thoại đi đường riêng ``POST /api/messages/audio``.
"""

from __future__ import annotations

import base64
from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from cuunan.api.deps import CenterDep
from cuunan.api.schemas import AttachmentOut
from cuunan.intake.channels.attachments import MAX_ATTACHMENT_BYTES, sniff
from cuunan.service.images import ImageUpload
from cuunan.store.staged import StagedImages

router = APIRouter()

TOO_LARGE_VI = "Ảnh quá lớn (tối đa 10 MB). Tin vẫn gửi được khi không có ảnh"
NOT_IMAGE_VI = "Tệp này không phải ảnh. Hãy chọn ảnh JPG, PNG hoặc WebP"
_HEIC_BRANDS = {b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"mif1", b"msf1"}


async def _image_body(request: Request) -> bytes | None:
    """Đọc theo mảnh; quá cỡ thì bỏ phần đã đọc và đọc nốt (``BodyLimit`` chặn ở 40 MB) để người gửi nhận được câu trả lời."""
    data, size = bytearray(), 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_ATTACHMENT_BYTES:
            data.clear()
        else:
            data += chunk
    return bytes(data) if size <= MAX_ATTACHMENT_BYTES else None


def _image_mime(data: bytes) -> str | None:
    """Loại ảnh theo nội dung, không theo tên tệp hay loại người gửi khai. HEIC được giữ dù máy chủ chưa đọc được."""
    if data[4:8] == b"ftyp" and data[8:12] in _HEIC_BRANDS:
        return "image/heic"
    kind, mime = sniff(data)
    return mime if kind == "image" else None


@router.post(
    "/api/attachments",
    status_code=201,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"image/*": {"schema": {"type": "string", "format": "binary"}}},
        }
    },
)
def post_attachment(body: Annotated[bytes | None, Depends(_image_body)], center: CenterDep) -> AttachmentOut:
    """Giữ tạm một ảnh trong bộ nhớ, trả mã để đưa vào ``attachment_ids`` của ``POST /api/messages``."""
    if body is None:
        raise HTTPException(413, TOO_LARGE_VI)
    if not body:
        raise HTTPException(422, "Thiếu tệp ảnh")
    mime = _image_mime(body)
    if mime is None:
        raise HTTPException(415, NOT_IMAGE_VI)
    return AttachmentOut(attachment_id=center.images.staged.put(body, mime))


def staged_uploads(staged: StagedImages, ids: Sequence[str]) -> list[ImageUpload]:
    """Ảnh còn giữ của các mã, mỗi mã một lần. Mã lạ hay hết hạn bị bỏ qua: thiếu ảnh không được chặn tin kêu cứu."""
    found = [staged.get(key) for key in dict.fromkeys(ids)]
    return [ImageUpload(s.mime, base64.b64encode(s.data).decode()) for s in found if s is not None]
