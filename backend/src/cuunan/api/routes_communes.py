"""Danh mục xã có tên cũ cho ô lọc nhiều xã của bàn trực (F12 T041, ``contracts/operator-console-api.md``)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from fastapi import APIRouter, Depends, Query

from cuunan.api.deps import CenterDep, require
from cuunan.geo.admin import AdminResolver
from cuunan.geo.communes import CommuneEntry, commune_catalog, search_communes

router = APIRouter(tags=["tham chiếu"])


@lru_cache(maxsize=4)
def _catalog(resolver: AdminResolver) -> list[CommuneEntry]:
    return commune_catalog(resolver)


@router.get("/api/reference/communes", dependencies=[Depends(require("console.read", read=True))])
def communes(center: CenterDep, q: str | None = Query(None, max_length=80)) -> list[dict[str, Any]]:
    """Mọi xã/phường MỚI trong địa bàn, mỗi xã kèm các tên cũ đã gộp. ``q``: lọc theo tên mới hoặc cũ, không dấu.

    Dữ liệu đơn vị hành chính chạy cục bộ; không có thông tin người dân. Chưa đòi danh tính (như các điểm đọc
    ``/api/reference/*`` khác ở GĐ0).
    """
    return [e.view() for e in search_communes(_catalog(center.resolver), q)]
