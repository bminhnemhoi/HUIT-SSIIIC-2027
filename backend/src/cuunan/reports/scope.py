"""Báo cáo nhanh và CAP theo xã của tài khoản (F26 FR-012, ``specs/026-auth-rbac/data-model.md`` mục 8).

Bản CAP mang tọa độ từng P1, P2, nên báo cáo theo cùng luật với danh sách sự vụ: chỉ sự vụ thuộc xã của tài khoản, cộng
sự vụ chưa rõ xã (I6). ``communes`` của báo cáo là ``None`` khi người lập không có phạm vi (chế độ demo): số của cả trạm chỉ
huy. Số đội không lọc, vì đội không gắn với xã nào và có thể được điều sang xã khác.
"""

from __future__ import annotations

from functools import lru_cache

from cuunan.auth.scope import UserScope
from cuunan.domain.models import Incident
from cuunan.geo.admin import AdminResolver
from cuunan.geo.communes import commune_catalog

NAMES_SHOWN = 3


def covers(communes: list[str] | None, incident: Incident) -> bool:
    return communes is None or UserScope(frozenset(communes)).refuses(incident) is None


def series_key(communes: list[str] | None) -> str:
    """Mỗi phạm vi một đợt CAP riêng: ``Update`` thay hẳn bản nó trỏ tới (CAP 1.2), nên bản của một xã không được thay
    bản của nhiều xã."""
    return "" if communes is None else ",".join(communes)


@lru_cache(maxsize=4)
def _commune_names(resolver: AdminResolver) -> dict[str, str]:
    return {e.commune_code: e.name for e in commune_catalog(resolver)}


def area_vi(communes: list[str] | None, resolver: AdminResolver, provinces: list[str]) -> str:
    """Địa bàn ghi ở tiêu đề báo cáo và CAP: tên các xã được đếm, để số của một xã không bị đọc thành số của cả tỉnh."""
    whole = ", ".join(provinces)
    if communes is None:
        return whole
    names = _commune_names(resolver)
    if names and names.keys() <= set(communes):
        return whole
    shown = [names.get(c, f"xã mã {c}") for c in communes[:NAMES_SHOWN]]
    more = len(communes) - len(shown)
    return ", ".join(shown) + (f" và {more} xã, phường khác" if more else "") + f", {whole}"
