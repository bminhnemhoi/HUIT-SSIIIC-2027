"""Giải địa chỉ không bao giờ gọi dịch vụ định vị trực tuyến (AG6, AG7).

``vietnamadminunits.convert_address`` tự gọi ArcGIS (``geopy``) khi xã cũ bị chia thành nhiều xã mới và chuỗi có
phần tên đường. ``AdminResolver`` đưa đoạn văn bản tự do của tin vào hàm đó, nên không chặn thì nội dung tin kêu cứu
rời máy, kể cả ở chế độ OFFLINE.
"""

from __future__ import annotations

import socket

import geopy.geocoders
import pytest

from cuunan.geo import AdminResolver, locate

# Tin S1 có thật trong kịch bản tổng hợp; trước khi chặn, chuỗi này làm thư viện gọi geocode.arcgis.com.
LEAKY_TEXT = (
    "Khẩn: 2 ông bà 82 và 85 tuổi liệt giường ở xã Hòa An, huyện Phú Hòa, tỉnh Phú Yên, nước lên nhanh"
)


@pytest.fixture
def online_geocode_forbidden(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    calls: list[str] = []

    def _spy(self, query, *a, **k):  # type: ignore[no-untyped-def]
        calls.append(str(query))
        raise AssertionError("gọi dịch vụ định vị trực tuyến")

    def _blocked(*_a: object, **_k: object) -> None:
        raise OSError("kiểm thử OFFLINE: mạng bị chặn")

    monkeypatch.setattr(geopy.geocoders.ArcGIS, "geocode", _spy)
    monkeypatch.setattr(socket, "create_connection", _blocked)
    monkeypatch.setattr(socket, "getaddrinfo", _blocked)
    return calls


def test_old_split_ward_with_street_text_is_resolved_offline(online_geocode_forbidden):
    resolver = AdminResolver(["Đắk Lắk"])
    loc = locate(LEAKY_TEXT, resolver)
    assert online_geocode_forbidden == []
    assert loc.commune_code  # vẫn ra xã mới (xã mặc định của thư viện), không mất vị trí


def test_library_geocoder_is_replaced_by_offline_stub(online_geocode_forbidden):
    from vietnamadminunits.converter import converter_2025

    assert converter_2025.get_geo_location("1 Lê Lợi, Hòa An, Phú Hòa, Phú Yên") is None
