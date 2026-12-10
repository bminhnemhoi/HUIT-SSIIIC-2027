"""Chặn lời gọi định vị trực tuyến ẩn trong ``vietnamadminunits`` (AG6, AG7).

``vietnamadminunits.convert_address`` (bản 1.0.4) gọi ``geopy.ArcGIS().geocode`` khi xã cũ bị chia thành nhiều xã
mới và chuỗi có phần tên đường. ``AdminResolver`` đưa đoạn văn bản tự do của tin kêu cứu vào hàm đó, nên không chặn
thì nội dung tin (có thể có tên, tuổi, địa chỉ) rời máy tới dịch vụ ở nước ngoài, kể cả ở chế độ OFFLINE, và máy demo
không có mạng sẽ chờ hết thời gian kết nối.

Thay hàm định vị của thư viện bằng hàm trả ``None``: thư viện khi đó chọn xã mới mặc định, giống hệt trường hợp chuỗi
không có tên đường. Kết quả tất định và chạy được không cần mạng. Định vị trực tuyến (nếu cần) chỉ đi qua cổng geo
có POL-003/POL-007 kiểm soát, không đi qua đường này.
"""

from __future__ import annotations

from vietnamadminunits.converter import converter_2025


def _no_online_geocode(_address: str) -> None:
    return None


def install() -> None:
    converter_2025.get_geo_location = _no_online_geocode  # pyright: ignore[reportAttributeAccessIssue]


install()
