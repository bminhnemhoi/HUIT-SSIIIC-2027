"""Danh mục xã có tên cũ cho ô lọc nhiều xã của bàn trực (F12 T041, ``contracts/operator-console-api.md``) và số đếm sự vụ
theo xã (F33, ``specs/033-province-command/contracts/province-api.md``)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from fastapi import APIRouter, Depends, Query

from cuunan.api.deps import CenterDep, OptionalActorDep, require
from cuunan.geo.admin import AdminResolver
from cuunan.geo.communes import CommuneEntry, commune_catalog, search_communes
from cuunan.province.models import ProvinceOverview
from cuunan.province.overview import build_overview
from cuunan.store.media import VN_TZ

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


@router.get("/api/province/overview", dependencies=[Depends(require("report.view", read=True))])
def province_overview(center: CenterDep, viewer: OptionalActorDep) -> ProvinceOverview:
    """Mỗi xã một hàng: sự vụ đang mở theo mức, P1 chưa có đội, dấu quá tải kèm con số; thêm hàng "chưa rõ xã" và hàng tổng.

    Số đếm của MỘT bàn trực, chỉ đọc, không có mã sự vụ, mã phiếu, tọa độ hay chữ của tin. Tổng bằng ``numbers`` của
    ``/api/reports/sitrep`` cùng lúc. Tài khoản theo xã chỉ có hàng của các xã mình, và tổng chỉ cộng các hàng đó."""
    names = {e.commune_code: e.name for e in _catalog(center.resolver)}
    with center.store.lock:  # mọi con số đếm trên cùng một trạng thái kho
        own = center.report_communes(viewer)
        incidents, area = center.report_basis(own)
        return build_overview(
            incidents,
            names,
            own=own,
            hidden=lambda inc: center.blind.hides(inc, viewer.actor_id) is True,
            now=center.now().astimezone(VN_TZ),
            area_vi=area,
            simulated=center.reports_are_drills,
        )
