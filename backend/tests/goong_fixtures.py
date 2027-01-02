"""Phản hồi Goong REST v2 TỔNG HỢP (dựng theo dạng đã đo ngày 10/12/2026), dùng chung cho kiểm thử.

Không chứa dữ liệu tải từ Goong: chỉ tên đơn vị hành chính công khai và mã địa điểm giả.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import httpx

FAKE_KEY = "test-goong-key-not-real-0000000000000000"

GEOCODE_COMMUNE = {
    "status": "OK",
    "results": [
        {
            "formatted_address": "Hòa Thịnh, Đắk Lắk",
            "geometry": {"location": {"lat": 12.968, "lng": 109.244}, "boundary": None},
            "place_id": "pid-xa-hoa-thinh",
            "plus_code": {"compound_code": "", "global_code": ""},
            "compound": {"commune": "Hòa Thịnh", "province": "Đắk Lắk"},
            "types": [],
            "name": "Hòa Thịnh",
            "deprecated_description": "Xã Hòa Đồng, Huyện Tây Hòa, Tỉnh Phú Yên",
            "deprecated_compound": {"district": "Tây Hòa", "commune": "Hòa Đồng", "province": "Phú Yên"},
        },
        {  # cấp tỉnh: vô dụng cho vị trí, phải bị bỏ
            "formatted_address": "Đắk Lắk",
            "geometry": {"location": {"lat": 12.7, "lng": 108.4}},
            "place_id": "pid-tinh",
            "compound": {"province": "Đắk Lắk"},
            "name": "Đắk Lắk",
        },
        {"formatted_address": "không có tọa độ", "place_id": "pid-hong"},
    ],
}

AUTOCOMPLETE = {
    "status": "OK",
    "predictions": [
        {
            "description": "Xã Hòa Thịnh, Đắk Lắk",
            "place_id": "pid-xa-hoa-thinh",
            "structured_formatting": {"main_text": "Xã Hòa Thịnh", "secondary_text": "Đắk Lắk"},
            "compound": {"commune": "Hòa Thịnh", "province": "Đắk Lắk"},
            "types": ["locality", "political"],
            "deprecated_description": "Xã Hòa Thịnh, Tây Hòa, Phú Yên",
            "deprecated_compound": {"district": "Tây Hòa", "commune": "Hòa Thịnh", "province": "Phú Yên"},
            "plus_code": {"compound_code": "+B57E Hòa Thịnh", "global_code": "314BT+B57E"},
        },
        {
            "description": "Mỹ Xuân, Hòa Thịnh, Đắk Lắk",
            "place_id": "pid-thon-my-xuan",
            "structured_formatting": {"main_text": "Mỹ Xuân", "secondary_text": "Hòa Thịnh, Đắk Lắk"},
            "compound": {"commune": "Hòa Thịnh", "province": "Đắk Lắk"},
            "types": ["administrative_area_level_2", "political"],
            "deprecated_description": "Mỹ Xuân, Xã Hòa Thịnh, Huyện Tây Hòa, Tỉnh Phú Yên",
            "deprecated_compound": {"district": "Tây Hòa", "commune": "Hòa Thịnh", "province": "Phú Yên"},
        },
        {
            "description": "Mỹ Xuân, Phú Hòa 1, Đắk Lắk",
            "place_id": "pid-xa-ben-canh",
            "structured_formatting": {"main_text": "Mỹ Xuân", "secondary_text": "Phú Hòa 1, Đắk Lắk"},
            "compound": {"commune": "Phú Hòa 1", "province": "Đắk Lắk"},
            "deprecated_compound": {"district": "Phú Hòa", "commune": "Hòa Định Đông", "province": "Phú Yên"},
        },
        {
            "description": "Mỹ Xuân, Xã Khác, Đắk Lắk",
            "place_id": "pid-ngoai-dia-ban",
            "structured_formatting": {"main_text": "Mỹ Xuân", "secondary_text": "Xã Khác, Đắk Lắk"},
            "compound": {"commune": "Xã Khác", "province": "Đắk Lắk"},
        },
        {
            "description": "Mỹ Xuân, Ia Grai, Gia Lai",
            "place_id": "pid-gia-lai",
            "structured_formatting": {"main_text": "Mỹ Xuân", "secondary_text": "Ia Grai, Gia Lai"},
            "compound": {"commune": "Ia Grai", "province": "Gia Lai"},
        },
        {"description": "thiếu place_id"},
    ],
}

DETAILS: dict[str, dict[str, Any]] = {
    "pid-thon-my-xuan": {
        "status": "OK",
        "result": {
            "place_id": "pid-thon-my-xuan",
            "formatted_address": "Mỹ Xuân, Hòa Thịnh, Đắk Lắk",
            "geometry": {"location": {"lat": 12.9010, "lng": 109.2610}},
            "compound": {"commune": "Hòa Thịnh", "province": "Đắk Lắk"},
            "name": "Mỹ Xuân",
            "types": ["administrative_area_level_2", "political"],
            "deprecated_description": "Mỹ Xuân, Hòa Thịnh, Tây Hòa, Phú Yên",
            "deprecated_compound": {"district": "Tây Hòa", "commune": "Hòa Thịnh", "province": "Phú Yên"},
        },
    },
    "pid-xa-hoa-thinh": {
        "status": "OK",
        "result": {
            "place_id": "pid-xa-hoa-thinh",
            "formatted_address": "Xã Hòa Thịnh, Đắk Lắk",
            "geometry": {"location": {"lat": 12.8896, "lng": 109.257}},
            "compound": {"commune": "Hòa Thịnh", "province": "Đắk Lắk"},
            "name": "Xã Hòa Thịnh",
            "types": ["locality", "political"],
        },
    },
    "pid-ngoai-dia-ban": {  # nhãn ghi Đắk Lắk nhưng tọa độ ở Hà Nội: phải bị loại vì ngoài khung địa bàn
        "status": "OK",
        "result": {
            "place_id": "pid-ngoai-dia-ban",
            "formatted_address": "Mỹ Xuân, Xã Khác, Đắk Lắk",
            "geometry": {"location": {"lat": 21.03, "lng": 105.85}},
            "compound": {"commune": "Xã Khác", "province": "Đắk Lắk"},
            "name": "Mỹ Xuân",
        },
    },
    "pid-xa-ben-canh": {  # trong địa bàn nhưng thuộc xã khác (cờ in_commune = False)
        "status": "OK",
        "result": {
            "place_id": "pid-xa-ben-canh",
            "formatted_address": "Mỹ Xuân, Phú Hòa 1, Đắk Lắk",
            "geometry": {"location": {"lat": 13.04, "lng": 109.21}},
            "compound": {"commune": "Phú Hòa 1", "province": "Đắk Lắk"},
            "name": "Mỹ Xuân",
            "deprecated_compound": {"district": "Phú Hòa", "commune": "Hòa Định Đông", "province": "Phú Yên"},
        },
    },
}

REVERSE = {
    "status": "OK",
    "results": [
        {
            "formatted_address": "Đường Chưa Đặt Tên, Phú Hòa 1, Đắk Lắk",
            "geometry": {"location": {"lat": 13.04507, "lng": 109.21643}},
            "place_id": "pid-duong",
            "compound": {"commune": "Phú Hòa 1", "province": "Đắk Lắk"},
            "types": [],
            "name": "Đường Chưa Đặt Tên",
            "deprecated_compound": {"district": "Phú Hòa", "commune": "Hòa Định Đông", "province": "Phú Yên"},
        }
    ],
}

MATRIX = {
    "rows": [
        {
            "elements": [
                {"distance": {"value": 13168}, "duration": {"value": 1319}, "status": "OK"},
                {"status": "ZERO_RESULTS"},
            ]
        }
    ]
}


def json_response(body: Any, status: int = 200, remaining: int | None = 993) -> httpx.Response:
    headers = {"X-RateLimit-Limit": "1000"}
    if remaining is not None:
        headers["X-RateLimit-Remaining"] = str(remaining)
    return httpx.Response(status, content=json.dumps(body, ensure_ascii=False).encode(), headers=headers)


class FakeGoong:
    """Máy chủ Goong giả cho ``httpx.MockTransport``: ghi lại mọi yêu cầu, trả phản hồi tổng hợp."""

    def __init__(self, override: Callable[[httpx.Request], httpx.Response | None] | None = None) -> None:
        self.requests: list[httpx.Request] = []
        self.override = override
        self.remaining = 993

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.override is not None and (resp := self.override(request)) is not None:
            return resp
        self.remaining -= 1
        path, q = request.url.path, request.url.params
        if q.get("api_key") != FAKE_KEY:
            return json_response({"error": {"code": "API_KEY_INVALID", "message": "invalid"}}, 403)
        if path == "/v2/place/autocomplete":
            return json_response(AUTOCOMPLETE, remaining=self.remaining)
        if path == "/v2/place/detail":
            body = DETAILS.get(q.get("place_id", ""))
            return json_response(body or {"status": "ZERO_RESULTS"}, remaining=self.remaining)
        if path == "/v2/geocode":
            return json_response(REVERSE if "latlng" in q else GEOCODE_COMMUNE, remaining=self.remaining)
        if path == "/v2/distancematrix":
            return json_response(MATRIX, remaining=self.remaining)
        return json_response({"error": {"code": "NOT_FOUND"}}, 404)

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self)

    @property
    def sent_text(self) -> str:
        """Toàn bộ những gì đã rời máy (URL đã giải mã), để kiểm không lọt PII."""
        return "\n".join(str(r.url.params) + " " + r.url.path for r in self.requests)


def forbid_network(request: httpx.Request) -> httpx.Response:
    raise AssertionError(f"không được gọi mạng: {request.url.path}")


# ------------------------------------------------------------------ Distance Matrix giả, đúng kích thước
def fake_duration(a: tuple[float, float], b: tuple[float, float]) -> int:
    """Thời gian "đường thật" giả: tất định, khác hẳn ước lượng đường chim bay."""
    return 60 + int(abs(a[0] - b[0]) * 50_000 + abs(a[1] - b[1]) * 50_000)


def parse_points(raw: str) -> list[tuple[float, float]]:
    return [(float(x), float(y)) for x, y in (p.split(",") for p in raw.split("|"))]


class MatrixServer:
    """Máy chủ Distance Matrix giả: tính ô theo ``fake_duration``, ghi lại kích thước từng yêu cầu."""

    def __init__(self, *, not_found: set[tuple[tuple[float, float], tuple[float, float]]] | None = None):
        self.requests: list[httpx.Request] = []
        self.sizes: list[tuple[int, int]] = []
        self.not_found = not_found or set()
        self.fail_from: int | None = None  # từ yêu cầu thứ n (0-based) trả HTTP 500
        self.remaining = 990

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert request.url.path == "/v2/distancematrix"
        q = request.url.params
        assert q["api_key"] == FAKE_KEY
        assert q["vehicle"] == "car"
        if self.fail_from is not None and len(self.requests) > self.fail_from:
            return json_response({"error": {"code": "INTERNAL"}}, 500)
        origins, dests = parse_points(q["origins"]), parse_points(q["destinations"])
        self.sizes.append((len(origins), len(dests)))
        self.remaining -= 1
        rows = []
        for a in origins:
            elements = []
            for b in dests:
                if (a, b) in self.not_found:
                    elements.append({"status": "NOT_FOUND"})
                else:
                    d = fake_duration(a, b)
                    elements.append({"distance": {"value": d * 10}, "duration": {"value": d}, "status": "OK"})
            rows.append({"elements": elements})
        return json_response({"rows": rows}, remaining=self.remaining)

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self)
