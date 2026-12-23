"""Nghe lại và xóa tin thoại (F20, ``specs/020-voice-intake/contracts/voice-intake-api.md`` mục 2, 3).

Quyền kiểm ở lớp dịch vụ và luôn đòi danh tính, kể cả ở chế độ demo: âm thanh nhận ra được người nói.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from cuunan.api.deps import CenterDep, require
from cuunan.api.schemas import VoiceOverdueOut, VoicePurgeIn, VoicePurgeOut
from cuunan.domain.state_machine import Actor
from cuunan.service.voice import PURGED_VI, VoiceKeptError
from cuunan.store.audio import AudioPurgedError

router = APIRouter()

Listener = Annotated[Actor, Depends(require("voice.listen", enforce="service"))]
Admin = Annotated[Actor, Depends(require("voice.purge", enforce="service"))]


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
