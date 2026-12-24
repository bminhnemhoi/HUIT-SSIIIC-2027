"""Xóa dữ liệu theo hạn lưu khi máy chủ đang chạy (F28, ``docs/minh-bach/chinh-sach-luu-giu.md``).

``GET`` chỉ xem trước; ``POST`` tính lại rồi xóa. Cả hai chỉ dành cho quản trị, kể cả ở chế độ demo. Máy chủ đã tắt thì
dùng lệnh ``cuunan-retention``.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends

from cuunan.api.deps import CenterDep, require
from cuunan.api.schemas import RetentionCounts, RetentionNotes, RetentionOut
from cuunan.domain.state_machine import Actor
from cuunan.service.retention import OP, Plan

router = APIRouter()

Admin = Annotated[Actor, Depends(require(OP, enforce="service"))]


def _out(plan: Plan, *, applied: bool, files_left: int = 0) -> RetentionOut:
    return RetentionOut(
        at=plan.at,
        applied=applied,
        due=RetentionCounts(**plan.counts.as_dict()),
        files_left=files_left,
        notes=RetentionNotes(**asdict(plan.notes)),
    )


@router.get("/api/retention")
def preview(center: CenterDep, actor: Admin) -> RetentionOut:
    return _out(center.retention.plan(actor), applied=False)


@router.post("/api/retention/apply")
def apply(center: CenterDep, actor: Admin) -> RetentionOut:
    plan, left = center.retention.apply(actor)
    return _out(plan, applied=True, files_left=left)
