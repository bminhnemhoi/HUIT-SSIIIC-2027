"""Danh mục xã/phường MỚI kèm các tên CŨ đã gộp vào, cho ô lọc nhiều xã của bàn trực (F12 T041, AC-F12-17).

Lấy từ danh bạ địa danh đã dựng sẵn trong ``AdminResolver`` (dữ liệu ``vietnamadminunits``, MIT, chạy cục bộ), nên
không thêm nguồn dữ liệu và không gọi mạng. Mỗi xã mới đúng một dòng, khóa bằng mã đơn vị.
"""

from __future__ import annotations

from dataclasses import dataclass

from cuunan.geo.admin import AdminResolver
from cuunan.nlp.normalize import fold

# Tiền tố loại đơn vị ở đầu tên cũ ("Xã Hòa Thịnh" → "Hòa Thịnh"); cụm dài đứng trước.
_TYPE_PREFIXES = ("Thị trấn ", "Phường ", "Xã ", "Đặc khu ")


@dataclass(frozen=True, slots=True)
class CommuneEntry:
    commune_code: str
    name: str  # tên đơn vị mới đầy đủ: "Xã Hòa Thịnh"
    province: str  # "Tỉnh Đắk Lắk"
    old_names: tuple[str, ...]  # tên ngắn các xã cũ đã gộp vào: ("Hòa Thịnh",)

    def view(self) -> dict[str, object]:
        return {
            "commune_code": self.commune_code,
            "name": self.name,
            "province": self.province,
            "old_names": list(self.old_names),
        }

    def matches(self, folded_query: str) -> bool:
        return any(folded_query in fold(t) for t in (self.name, *self.old_names))


def _short_old_name(old_text: str) -> str:
    """Tên xã cũ ở đầu ``"Xã Hòa Thịnh, Huyện Tây Hòa, Tỉnh Phú Yên"``, bỏ tiền tố loại đơn vị."""
    first = old_text.split(",")[0].strip()
    for prefix in _TYPE_PREFIXES:
        if first.startswith(prefix):
            return first[len(prefix) :].strip()
    return first


def commune_catalog(resolver: AdminResolver) -> list[CommuneEntry]:
    """Mọi xã/phường mới trong địa bàn hoạt động, sắp theo tên (rồi mã), kèm tên cũ đã gộp."""
    names: dict[str, tuple[str, str]] = {}
    olds: dict[str, set[str]] = {}
    for place in resolver._places:
        m = place.match
        names.setdefault(m.ward_code, (m.ward, m.province))
        if m.old_text:
            olds.setdefault(m.ward_code, set()).add(_short_old_name(m.old_text))
    entries = [
        CommuneEntry(code, name, province, tuple(sorted(olds.get(code, ()))))
        for code, (name, province) in names.items()
    ]
    return sorted(entries, key=lambda e: (e.name, e.commune_code))


def search_communes(catalog: list[CommuneEntry], query: str | None) -> list[CommuneEntry]:
    """Lọc theo tên mới hoặc tên cũ, không phân biệt dấu và hoa thường; ``query`` rỗng thì giữ nguyên."""
    q = fold(query or "").strip()
    return [e for e in catalog if e.matches(q)] if q else catalog
