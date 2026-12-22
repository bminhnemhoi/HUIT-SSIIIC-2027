"""Hàng phản ánh của người có dữ liệu bị xử lý (F28 T073, Luật 91/2025/QH15 Điều 19 khoản 2 điểm d).

Hợp đồng: ``specs/028-transparency-pack/contracts/kenh-phan-anh.md`` mục 3. Quyền kiểm ở lớp dịch vụ: hàng và các thao
tác cho ``chi_huy``, ``quan_tri`` (``data_request.handle``); xem số để gọi lại chỉ ``chi_huy`` (``data_request.contact``).
Đọc hàng cũng đòi danh tính, kể cả ở chế độ demo, vì hàng mang chữ tin của người dân. Tin phản ánh đi vào qua cổng tiếp
nhận (``POST /api/messages`` và bộ nối kênh), không qua đây.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from cuunan.api.deps import CenterDep, require
from cuunan.api.schemas import DataRequestCloseIn, DataRequestContactOut, DataRequestOut, DataRequestRespondIn
from cuunan.domain.state_machine import Actor
from cuunan.service.center import DataRequestStateError

router = APIRouter()

Handler = Annotated[Actor, Depends(require("data_request.handle", enforce="service"))]
Commander = Annotated[Actor, Depends(require("data_request.contact", enforce="service"))]


@router.get("/api/data-requests", response_model=list[DataRequestOut])
def list_data_requests(center: CenterDep, actor: Handler) -> list[dict[str, Any]]:
    return center.data_requests(actor)


@router.post("/api/data-requests/{request_id}/respond", response_model=DataRequestOut)
def respond_data_request(
    request_id: str, body: DataRequestRespondIn, center: CenterDep, actor: Handler
) -> dict[str, Any]:
    try:
        return center.respond_data_request(request_id, body.kind, actor)
    except DataRequestStateError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.post("/api/data-requests/{request_id}/close", response_model=DataRequestOut)
def close_data_request(
    request_id: str, body: DataRequestCloseIn, center: CenterDep, actor: Handler
) -> dict[str, Any]:
    try:
        return center.close_data_request(request_id, body.outcome, body.note, actor)
    except DataRequestStateError as exc:
        raise HTTPException(409, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/api/data-requests/{request_id}/contact", response_model=DataRequestContactOut)
def data_request_contact(request_id: str, center: CenterDep, actor: Commander) -> dict[str, str]:
    return {"phone": center.data_request_contact(request_id, actor)}
