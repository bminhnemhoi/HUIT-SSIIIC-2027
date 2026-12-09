"""Máy khách Goong REST API v2 (https://help.goong.io, mục REST API V2).

Khóa REST ("API Key") chỉ truyền qua tham số ``api_key`` — nên URL chứa khóa. Vì vậy:

* mọi lỗi được gói thành ``GoongError`` với mã và câu tiếng Việt, KHÔNG kèm URL, KHÔNG xâu chuỗi
  ngoại lệ httpx (``raise`` nằm ngoài khối ``except`` nên ``__context__`` rỗng);
* bộ lọc log xóa ``api_key=...`` khỏi bản ghi của httpx/httpcore (httpx log URL ở mức INFO);
* chỉ ghi log đường dẫn + mã lỗi.

Luôn xin ``has_deprecated_administrative_unit=true`` để có cả tên đơn vị CŨ (trước 1/7/2025).
Bỏ qua ``plus_code`` của Goong vì không phải Open Location Code chuẩn.
"""

from __future__ import annotations

import logging
import re
import threading
from typing import Any

import httpx
from pydantic import SecretStr

from cuunan.domain.enums import LocationResolution as R
from cuunan.geo.ports import GeoCandidate, Suggestion
from cuunan.nlp.normalize import fold

log = logging.getLogger(__name__)

PROVIDER = "goong"
DEFAULT_BASE_URL = "https://rsapi.goong.io"
# Bán kính mặc định của ứng viên cấp xã khi chưa biết diện tích xã (GeoService tinh chỉnh lại)
COMMUNE_DEFAULT_M = 3000
HAMLET_M = 1000
STREET_M = 100

_MESSAGES = {
    "API_KEY_INVALID": "Khóa Goong không hợp lệ",
    "API_KEY_UNAUTHORIZED": "Khóa Goong không có quyền dùng dịch vụ này",
    "API_KEY_MISSING": "Thiếu khóa Goong",
    "RATE_LIMITED": "Goong báo vượt hạn mức gọi",
    "OVER_QUERY_LIMIT": "Goong báo vượt hạn mức gọi",
    "REQUEST_DENIED": "Goong từ chối yêu cầu",
    "INVALID_REQUEST": "Goong báo yêu cầu không hợp lệ",
    "NETWORK": "Không kết nối được tới Goong",
    "BAD_RESPONSE": "Goong trả về dữ liệu không đọc được",
}
_FATAL_CODES = frozenset({"API_KEY_INVALID", "API_KEY_UNAUTHORIZED", "API_KEY_MISSING", "REQUEST_DENIED"})
_RATE_CODES = frozenset({"RATE_LIMITED", "OVER_QUERY_LIMIT"})
# Lỗi do chính yêu cầu (mã địa điểm lạ, truy vấn sai): Goong vẫn khỏe, không tính vào ngắt mạch
_REQUEST_CODES = frozenset({"INVALID_REQUEST", "NOT_FOUND", "ZERO_RESULTS", "INVALID_ARGUMENT"})
_REQUEST_HTTP = frozenset({400, 404, 422})
_CODE_CHARS = re.compile(r"[^A-Z0-9_]")
_PLACE_ID = re.compile(r"^[A-Za-z0-9_\-]{1,512}$")
_KEY_PARAM = re.compile(r"(api_key=)[^&\s\"'<>]+", re.I)
_STREET_TYPES = frozenset(
    {"street_address", "house_number", "premise", "building", "route", "alley", "site", "point_of_interest"}
)
_TYPE_PREFIX = re.compile(r"^(xa|phuong|thi tran|dac khu|tinh|thanh pho)\s+")
_STREET_NAME = re.compile(r"^(duong|pho|ngo|hem|kiet|so|so nha|quoc lo|tinh lo|ql|dt)\b|^\d")


class GoongError(RuntimeError):
    """Lỗi gọi Goong. ``str()`` chỉ gồm mã, mã HTTP và câu tiếng Việt — không bao giờ có URL hay khóa.

    ``sent=False``: lỗi phát hiện ngay trên máy (ví dụ mã địa điểm sai dạng), chưa có yêu cầu nào tới
    Goong — không tốn lượt, không tính vào ngắt mạch.
    """

    def __init__(self, code: str, http_status: int | None, message_vi: str, *, sent: bool = True) -> None:
        self.code = code
        self.http_status = http_status
        self.message_vi = message_vi
        self.sent = sent
        http = f" (HTTP {http_status})" if http_status else ""
        super().__init__(f"goong {code}{http}: {message_vi}")

    @property
    def fatal(self) -> bool:
        """Lỗi khóa/quyền: gọi lại cũng không khỏi, nên ngắt mạch ngay."""
        return self.code in _FATAL_CODES

    @property
    def rate_limited(self) -> bool:
        return self.code in _RATE_CODES

    @property
    def trips_breaker(self) -> bool:
        """Lỗi phía dịch vụ/mạng (mất kết nối, quá giờ, 5xx, dữ liệu hỏng, khóa, hạn mức) mới tính vào
        ngắt mạch; lỗi do một yêu cầu cụ thể (mã địa điểm lạ, HTTP 400/404) thì không."""
        if not self.sent:
            return False
        if self.fatal or self.rate_limited:
            return True
        return self.code not in _REQUEST_CODES and self.http_status not in _REQUEST_HTTP


class _RedactKeyFilter(logging.Filter):
    """Xóa giá trị ``api_key`` khỏi bản ghi log (httpx ghi URL đầy đủ ở mức INFO)."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
        except Exception:  # bản ghi hỏng định dạng: để logging tự xử lý như cũ
            return True
        if "api_key=" in msg.lower():
            record.msg = _KEY_PARAM.sub(r"\1***", msg)
            record.args = None
        return True


_LOGGERS_TO_SCRUB = ("httpx", "httpcore", "httpcore.http11", "httpcore.http2", "httpcore.connection")


def install_log_scrubber() -> None:
    for name in _LOGGERS_TO_SCRUB:
        lg = logging.getLogger(name)
        if not any(isinstance(f, _RedactKeyFilter) for f in lg.filters):
            lg.addFilter(_RedactKeyFilter())


def _clean_code(raw: object, fallback: str) -> str:
    code = _CODE_CHARS.sub("", str(raw or "").upper())[:40]
    return code or fallback


def _str(obj: Any, key: str) -> str | None:
    v = obj.get(key) if isinstance(obj, dict) else None
    return v.strip() if isinstance(v, str) and v.strip() else None


def valid_place_id(place_id: str) -> bool:
    """Mã địa điểm Goong hợp lệ về hình thức (chữ, số, ``_``, ``-``; tối đa 512 ký tự)."""
    return bool(_PLACE_ID.match(place_id))


def _float(v: Any) -> float | None:
    if isinstance(v, bool) or not isinstance(v, int | float):
        return None
    return float(v)


def _plain(name: str | None) -> str:
    """Tên đã gấp, bỏ tiền tố loại đơn vị: "Xã Hòa Thịnh" → "hoa thinh"."""
    return _TYPE_PREFIX.sub("", fold(name or "")).strip()


def granularity(
    name: str | None, types: list[str], commune: str | None, province: str | None
) -> tuple[R, int] | None:
    """Độ phân giải và bán kính bất định theo loại kết quả. ``None`` = kết quả cấp tỉnh (vô dụng)."""
    n = _plain(name)
    if n and province and n == _plain(province):
        return None
    if set(types) & _STREET_TYPES or _STREET_NAME.search(n):
        return R.SO_NHA, STREET_M
    if (
        not n
        or (commune and n == _plain(commune))
        or fold(name or "").startswith(("xa ", "phuong ", "thi tran "))
    ):
        return R.XA, COMMUNE_DEFAULT_M
    return R.THON_TO, HAMLET_M


def _admin(obj: dict[str, Any]) -> dict[str, str | None]:
    comp = obj.get("compound") if isinstance(obj.get("compound"), dict) else {}
    dep = obj.get("deprecated_compound") if isinstance(obj.get("deprecated_compound"), dict) else {}
    return {
        "commune_new": _str(comp, "commune"),
        "province": _str(comp, "province"),
        "commune_old": _str(dep, "commune"),
        "district_old": _str(dep, "district"),
        "old_label": _str(obj, "deprecated_description"),
    }


def parse_place(obj: Any) -> GeoCandidate | None:
    """Một phần tử ``results[]`` của geocode/reverse hoặc ``result`` của place/detail."""
    if not isinstance(obj, dict):
        return None
    geom = obj.get("geometry")
    loc = geom.get("location") if isinstance(geom, dict) else None
    lat = _float(loc.get("lat")) if isinstance(loc, dict) else None
    lon = _float(loc.get("lng")) if isinstance(loc, dict) else None
    if lat is None or lon is None:
        return None
    admin = _admin(obj)
    types = [t for t in obj.get("types") or [] if isinstance(t, str)]
    name = _str(obj, "name")
    grain = granularity(name, types, admin["commune_new"], admin["province"])
    if grain is None:
        return None
    place_id = _str(obj, "place_id")
    return GeoCandidate(
        lat=lat,
        lon=lon,
        label=_str(obj, "formatted_address") or name or "",
        resolution=grain[0],
        uncertainty_m=grain[1],
        source="live",
        provider=PROVIDER,
        place_ref=f"goong:{place_id}" if place_id and _PLACE_ID.match(place_id) else None,
        commune_new=admin["commune_new"],
        province=admin["province"],
        commune_old=admin["commune_old"],
        district_old=admin["district_old"],
        old_label=admin["old_label"],
    )


def parse_prediction(obj: Any) -> Suggestion | None:
    if not isinstance(obj, dict):
        return None
    place_id = _str(obj, "place_id")
    if not place_id or not _PLACE_ID.match(place_id):
        return None
    fmt = obj.get("structured_formatting") if isinstance(obj.get("structured_formatting"), dict) else {}
    label = _str(fmt, "main_text") or _str(obj, "description")
    if not label:
        return None
    admin = _admin(obj)
    return Suggestion(
        label=label,
        secondary=_str(fmt, "secondary_text"),
        place_ref=f"goong:{place_id}",
        lat=None,
        lon=None,
        commune_new=admin["commune_new"],
        province=admin["province"],
        commune_old=admin["commune_old"],
        source="live",
        provider=PROVIDER,
        old_label=admin["old_label"],
    )


def _matrix_cell(el: Any) -> tuple[int, int] | None:
    # Tài liệu Goong ghi cả "OK" lẫn "ok": so không phân biệt hoa thường
    if not isinstance(el, dict) or str(el.get("status", "OK")).strip().upper() != "OK":
        return None
    dist = el.get("distance")
    dur = el.get("duration")
    d = _float(dist.get("value")) if isinstance(dist, dict) else None
    t = _float(dur.get("value")) if isinstance(dur, dict) else None
    return (int(d), int(t)) if d is not None and t is not None else None


class GoongClient:
    """Gọi đồng bộ (endpoint FastAPI đồng bộ chạy trong threadpool). ``transport`` để kiểm thử."""

    provider = PROVIDER

    def __init__(
        self,
        api_key: SecretStr,
        base_url: str = DEFAULT_BASE_URL,
        timeout_s: float = 3.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        if not api_key.get_secret_value().strip():
            raise GoongError("API_KEY_MISSING", None, _MESSAGES["API_KEY_MISSING"])
        install_log_scrubber()
        self._key = api_key
        self._timeout_s = timeout_s
        self._host = httpx.URL(base_url).host
        self._http = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout_s,
            transport=transport,
            follow_redirects=False,
            headers={"Accept": "application/json", "User-Agent": "cuunan-geo/0.1"},
        )
        # Hạn mức theo header của lần gọi gần nhất (mọi luồng; cho lệnh kiểm khóa). GeoService dùng
        # ``last_quota()``: header của lượt gọi gần nhất TRONG LUỒNG ĐÓ, rỗng nếu lượt đó không có phản hồi.
        self.quota_remaining: int | None = None
        self.quota_limit: int | None = None
        self.calls = 0
        self._local = threading.local()

    def __repr__(self) -> str:
        return f"GoongClient(host={self._host!r})"

    def close(self) -> None:
        self._http.close()

    # ------------------------------------------------------------------ HTTP
    def last_quota(self) -> tuple[int | None, int | None]:
        """(Remaining, Limit) theo header của lượt gọi gần nhất trong luồng hiện tại.

        ``(None, None)`` nếu lượt đó không nhận được phản hồi (mất mạng, quá giờ) hoặc không có header:
        khi đó đừng lấy số cũ của luồng khác hay của hôm qua.
        """
        return getattr(self._local, "quota", (None, None))

    def _read_quota(self, headers: httpx.Headers) -> None:
        got: dict[str, int] = {}
        for attr, name in (
            ("quota_remaining", "x-ratelimit-remaining"),
            ("quota_limit", "x-ratelimit-limit"),
        ):
            raw = headers.get(name)
            if raw is not None and raw.strip().lstrip("-").isdigit():
                got[attr] = int(raw.strip())
                setattr(self, attr, got[attr])
        self._local.quota = (got.get("quota_remaining"), got.get("quota_limit"))

    def _get(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        self._local.quota = (None, None)
        query = {**params, "api_key": self._key.get_secret_value().strip()}
        resp: httpx.Response | None = None
        err: GoongError | None = None
        try:
            resp = self._http.get(path, params=query)
        except httpx.TimeoutException:
            err = GoongError("TIMEOUT", None, f"Goong không phản hồi trong {self._timeout_s:g} giây")
        except httpx.HTTPError:
            err = GoongError("NETWORK", None, _MESSAGES["NETWORK"])
        if err is None and resp is not None:
            self.calls += 1
            self._read_quota(resp.headers)
            err = self._status_error(resp)
        data: Any = None
        if err is None and resp is not None:
            try:
                data = resp.json()
            except ValueError:
                data = None
            if not isinstance(data, dict):
                err = GoongError("BAD_RESPONSE", resp.status_code, _MESSAGES["BAD_RESPONSE"])
            else:
                status = data.get("status")
                if status not in (None, "OK", "ZERO_RESULTS"):
                    code = _clean_code(status, "BAD_RESPONSE")
                    err = GoongError(
                        code, resp.status_code, _MESSAGES.get(code, f"Goong trả trạng thái {code}")
                    )
        if err is not None:
            # Chỉ đường dẫn + mã: không URL (có khóa), không truy vấn (có thể có địa danh của người dân)
            log.warning("goong %s thất bại: %s", path, err.code)
            raise err
        assert isinstance(data, dict)
        return data

    @staticmethod
    def _status_error(resp: httpx.Response) -> GoongError | None:
        if resp.status_code == 200:
            return None
        if resp.status_code == 429:
            return GoongError("RATE_LIMITED", 429, _MESSAGES["RATE_LIMITED"])
        code = "HTTP_ERROR"
        try:
            body = resp.json()
            raw = body.get("error", {}).get("code") if isinstance(body, dict) else None
            code = _clean_code(raw, code) if raw else code
        except (ValueError, AttributeError):
            pass
        return GoongError(
            code, resp.status_code, _MESSAGES.get(code, f"Goong trả lỗi HTTP {resp.status_code}")
        )

    @staticmethod
    def _list(data: dict[str, Any], key: str) -> list[Any]:
        """``data[key]`` phải là danh sách (thiếu thì coi như rỗng); sai kiểu thì là ``BAD_RESPONSE``."""
        value = data.get(key)
        if value is None:
            return []
        if not isinstance(value, list):
            log.warning("goong trả %s sai kiểu", key)
            raise GoongError("BAD_RESPONSE", None, _MESSAGES["BAD_RESPONSE"])
        return value

    # ------------------------------------------------------------------ API
    def geocode(self, address: str) -> list[GeoCandidate]:
        data = self._get("/v2/geocode", {"address": address, "has_deprecated_administrative_unit": "true"})
        return [c for r in self._list(data, "results") if (c := parse_place(r)) is not None]

    def reverse(self, lat: float, lon: float) -> list[GeoCandidate]:
        data = self._get(
            "/v2/geocode", {"latlng": f"{lat:.6f},{lon:.6f}", "has_deprecated_administrative_unit": "true"}
        )
        return [c for r in self._list(data, "results") if (c := parse_place(r)) is not None]

    def autocomplete(
        self,
        text: str,
        near: tuple[float, float] | None = None,
        limit: int = 5,
        radius_km: float | None = None,
    ) -> list[Suggestion]:
        params = {
            "input": text,
            "limit": str(max(1, min(limit, 10))),
            "has_deprecated_administrative_unit": "true",
        }
        if near is not None:
            params["location"] = f"{near[0]:.6f},{near[1]:.6f}"
            if radius_km is not None:
                params["radius"] = f"{radius_km:g}"  # tài liệu Goong: đơn vị km
        data = self._get("/v2/place/autocomplete", params)
        return [s for p in self._list(data, "predictions") if (s := parse_prediction(p)) is not None]

    def place_detail(self, place_id: str) -> GeoCandidate | None:
        if not valid_place_id(place_id):
            raise GoongError("INVALID_REQUEST", None, "Mã địa điểm không hợp lệ", sent=False)
        data = self._get(
            "/v2/place/detail", {"place_id": place_id, "has_deprecated_administrative_unit": "true"}
        )
        cand = parse_place(data.get("result"))
        if cand is not None and cand.place_ref is None:
            cand = cand.with_(place_ref=f"goong:{place_id}")
        return cand

    def distance_matrix(
        self,
        origins: list[tuple[float, float]],
        destinations: list[tuple[float, float]],
        vehicle: str = "car",
    ) -> list[list[tuple[int, int] | None]]:
        """Ma trận (khoảng cách m, thời gian s); ô ``None`` khi Goong không tìm được đường."""

        def pts(xs: list[tuple[float, float]]) -> str:
            return "|".join(f"{a:.5f},{b:.5f}" for a, b in xs)

        data = self._get(
            "/v2/distancematrix",
            {"origins": pts(origins), "destinations": pts(destinations), "vehicle": vehicle},
        )
        out: list[list[tuple[int, int] | None]] = []
        for row in self._list(data, "rows"):
            cells: list[tuple[int, int] | None] = []
            elements = row.get("elements") if isinstance(row, dict) else None
            for el in elements if isinstance(elements, list) else []:
                cells.append(_matrix_cell(el))
            out.append(cells)
        if len(out) != len(origins) or any(len(r) != len(destinations) for r in out):
            raise GoongError("BAD_RESPONSE", None, "Ma trận Goong sai kích thước")
        return out
