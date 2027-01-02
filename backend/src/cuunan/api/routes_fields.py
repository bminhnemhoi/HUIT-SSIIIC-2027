"""F13 sửa trường trên sự vụ (GĐ1, ``contracts/human-review-api.md``): ``PATCH /api/incidents/{id}/fields``.

Router riêng để không đụng ``main.py``. Danh tính demo như mọi lệnh ghi (``X-Actor-Id``, ``X-Actor-Role``); vai
(``truc_xa``, ``chi_huy``) do ``CommandCenter`` kiểm. Lỗi: 403 sai vai, 409 lý do trống / không có gì đổi / sự vụ đã
đóng, 422 sai lược đồ (số người ngoài 1..500, lý do ngắn hơn 3 ký tự, mã nhóm hay nguy hiểm lạ).
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from cuunan.api.deps import CenterDep, require
from cuunan.domain.enums import Hazard, Vulnerable
from cuunan.domain.models import RereadField
from cuunan.domain.state_machine import Actor

router = APIRouter(tags=["sua-truong"])


class EditFieldsIn(BaseModel):
    people_count: int | None = Field(default=None, ge=1, le=500, description="số người đúng theo người trực")
    vulnerable: list[Vulnerable] | None = Field(
        default=None, description="THAY cả danh sách nhóm dễ tổn thương"
    )
    hazards: list[Hazard] | None = Field(default=None, description="THAY cả danh sách loại nguy hiểm")
    confirmed: list[RereadField] = Field(
        default_factory=list,
        max_length=5,
        description='trường có cờ "đọc lại" mà người trực đã đọc lại với người gọi và thấy đúng (F20)',
    )
    confirmed_marks: dict[RereadField, str] = Field(
        default_factory=dict,
        max_length=5,
        description="dấu `reread_marks` của chi tiết sự vụ lúc người trực đọc lại, cho từng trường ở `confirmed`; lệch thì 409",
    )
    reason: str = Field(min_length=3, max_length=500)


@router.patch("/api/incidents/{incident_id}/fields")
def edit_fields(
    incident_id: str,
    body: EditFieldsIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("incident.edit_fields", enforce="service"))],
) -> dict[str, Any]:
    """Sửa số người, nhóm dễ tổn thương, loại nguy hiểm của sự vụ; tin gốc không đổi. Trả chi tiết sau khi xếp lại."""
    return center.fields.edit(
        incident_id,
        actor,
        body.reason,
        people_count=body.people_count,
        vulnerable=body.vulnerable,
        hazards=body.hazards,
        confirmed=body.confirmed,
        marks=body.confirmed_marks,
    )
