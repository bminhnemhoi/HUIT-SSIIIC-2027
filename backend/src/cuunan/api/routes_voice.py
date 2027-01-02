"""Nhận, nghe lại và xóa tin thoại (F20, ``specs/020-voice-intake/contracts/voice-intake-api.md``).

Gửi tin thoại là điểm công khai như ``POST /api/messages``. Quyền nghe và xóa kiểm ở lớp dịch vụ và luôn đòi danh tính, kể
cả ở chế độ demo: âm thanh nhận ra được người nói.
"""

from __future__ import annotations

from typing import Annotated, NamedTuple

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response

from cuunan.api.deps import CenterDep, require
from cuunan.api.schemas import VoiceOverdueOut, VoicePurgeIn, VoicePurgeOut, VoiceTicketOut
from cuunan.comms.templates import render
from cuunan.domain.enums import Channel, SenderKind
from cuunan.domain.state_machine import Actor
from cuunan.service.voice import PURGED_VI, VoiceKeptError
from cuunan.store.audio import AudioPurgedError

router = APIRouter()

Listener = Annotated[Actor, Depends(require("voice.listen", enforce="service"))]
Admin = Annotated[Actor, Depends(require("voice.purge", enforce="service"))]

# Tệp lớn hơn mức này không được giữ (như trần của ``POST /api/messages``), tin vẫn được ghi nhận [Mục tiêu]
MAX_VOICE_BODY = 40 * 1024 * 1024


class AudioBody(NamedTuple):
    data: bytes
    too_large: bool


async def _audio_body(request: Request) -> AudioBody:
    """Âm thanh là thân yêu cầu. Đọc theo mảnh; quá trần thì bỏ phần đã đọc và chỉ đọc nốt chừng ba lần trần nữa, đủ để
    người gửi còn nhận được mã phiếu."""
    data, size = bytearray(), 0
    async for chunk in request.stream():
        size += len(chunk)
        if size <= MAX_VOICE_BODY:
            data += chunk
            continue
        data.clear()
        if size > 4 * MAX_VOICE_BODY:
            break
    return AudioBody(bytes(data), size > MAX_VOICE_BODY)


@router.post(
    "/api/messages/audio",
    status_code=202,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"audio/*": {"schema": {"type": "string", "format": "binary"}}},
        }
    },
)
def post_voice(
    body: Annotated[AudioBody, Depends(_audio_body)],
    center: CenterDep,
    content_type: Annotated[str, Header(include_in_schema=False)] = "",
    # Số và loại người gửi nằm ở tiêu đề, không ở địa chỉ: nhật ký truy cập ghi địa chỉ
    x_sender_kind: Annotated[SenderKind, Header()] = SenderKind.KHONG_RO,
    x_sender_phone: Annotated[
        str | None, Header(max_length=20, description="Chỉ lưu trong kho PII; AI không thấy")
    ] = None,
    idempotency_key: Annotated[str | None, Header(min_length=8, max_length=128)] = None,
) -> VoiceTicketOut:
    """Nhận một tin thoại, trả mã phiếu ngay; phiên âm chạy sau. Tệp quá lớn hay không đọc được vẫn được ghi nhận và chờ
    người nghe (AC-F20-10); chỉ yêu cầu không có âm thanh mới bị từ chối."""
    if not body.data and not body.too_large:
        raise HTTPException(422, "Thiếu tệp âm thanh")
    got = center.ingest_audio(
        body.data,
        content_type,
        sender_kind=x_sender_kind,
        phone=x_sender_phone,
        idempotency_key=f"http:{idempotency_key}" if idempotency_key else None,
        too_large=body.too_large,
    )

    def said(template: str) -> str:
        return render(template, ticket=got.receipt.ticket_code, channel=Channel.WEB, contact_ref=None).body_vi

    return VoiceTicketOut(
        ticket_code=got.receipt.ticket_code,
        ack_vi=said("TIEP_NHAN"),
        transcript_status=got.status,
        ask_text_vi=said("XIN_NHAN_CHU") if got.status == "giu_cho" else None,
    )


@router.get("/api/messages/{msg_id}/audio", response_class=Response)
def listen(
    msg_id: str, center: CenterDep, actor: Listener, index: Annotated[int, Query(ge=0, le=9)] = 0
) -> Response:
    try:
        data, mime = center.voice.listen(msg_id, index, actor)
    except AudioPurgedError:
        raise HTTPException(410, PURGED_VI) from None
    return Response(
        data, media_type=mime, headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    )


@router.post("/api/messages/{msg_id}/audio/purge")
def purge(msg_id: str, body: VoicePurgeIn, center: CenterDep, actor: Admin) -> VoicePurgeOut:
    try:
        return VoicePurgeOut(msg_id=msg_id, purged=center.voice.purge(msg_id, body.reason, body.note, actor))
    except VoiceKeptError as exc:
        raise HTTPException(409, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/api/audio/overdue")
def overdue(center: CenterDep, actor: Admin) -> list[VoiceOverdueOut]:
    return [VoiceOverdueOut.model_validate(row) for row in center.voice.overdue(actor)]
