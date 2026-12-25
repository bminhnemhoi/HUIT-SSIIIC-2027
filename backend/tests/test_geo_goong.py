"""Máy khách Goong: đọc đúng phản hồi, ánh xạ lỗi, và KHÔNG BAO GIỜ lộ khóa."""

import logging

import httpx
import pytest
from pydantic import SecretStr

from cuunan.domain.enums import LocationResolution
from cuunan.geo.online.goong import GoongClient, GoongError
from tests.goong_fixtures import FAKE_KEY, FakeGoong, json_response


def _client(handler) -> GoongClient:
    return GoongClient(SecretStr(FAKE_KEY), "https://goong.test", 2.0, httpx.MockTransport(handler))


def test_geocode_parses_new_and_old_units_and_reads_quota():
    fake = FakeGoong()
    c = _client(fake)
    out = c.geocode("Hòa Thịnh, Đắk Lắk")
    assert len(out) == 1  # bỏ kết quả cấp tỉnh và kết quả thiếu tọa độ
    cand = out[0]
    assert (cand.lat, cand.lon) == (12.968, 109.244)
    assert cand.commune_new == "Hòa Thịnh"
    assert cand.province == "Đắk Lắk"
    assert (cand.commune_old, cand.district_old) == ("Hòa Đồng", "Tây Hòa")
    assert cand.resolution == LocationResolution.XA
    assert cand.source == "live"
    assert cand.provider == "goong"
    assert cand.place_ref == "goong:pid-xa-hoa-thinh"
    q = fake.requests[0].url.params
    assert q["address"] == "Hòa Thịnh, Đắk Lắk"
    assert q["has_deprecated_administrative_unit"] == "true"
    assert c.quota_remaining == 992
    assert c.quota_limit == 1000
    assert c.calls == 1


def test_autocomplete_has_no_coordinates_and_keeps_old_label():
    fake = FakeGoong()
    out = _client(fake).autocomplete("my xuan hoa thinh", near=(12.89, 109.257), limit=5, radius_km=30)
    assert [s.place_ref for s in out] == [
        "goong:pid-xa-hoa-thinh",
        "goong:pid-thon-my-xuan",
        "goong:pid-xa-ben-canh",
        "goong:pid-ngoai-dia-ban",
        "goong:pid-gia-lai",
    ]  # phần tử thiếu place_id bị bỏ
    hamlet = out[1]
    assert hamlet.label == "Mỹ Xuân"
    assert hamlet.secondary == "Hòa Thịnh, Đắk Lắk"
    assert hamlet.lat is None
    assert hamlet.lon is None
    assert hamlet.commune_old == "Hòa Thịnh"
    assert hamlet.old_label == "Mỹ Xuân, Xã Hòa Thịnh, Huyện Tây Hòa, Tỉnh Phú Yên"
    q = fake.requests[0].url.params
    assert q["input"] == "my xuan hoa thinh"
    assert q["location"] == "12.890000,109.257000"
    assert q["radius"] == "30"
    assert q["limit"] == "5"


def test_place_detail_hamlet_and_commune_granularity():
    c = _client(FakeGoong())
    hamlet = c.place_detail("pid-thon-my-xuan")
    assert hamlet is not None
    assert hamlet.resolution == LocationResolution.THON_TO
    assert hamlet.uncertainty_m == 1000
    assert hamlet.label == "Mỹ Xuân, Hòa Thịnh, Đắk Lắk"
    commune = c.place_detail("pid-xa-hoa-thinh")
    assert commune is not None
    assert commune.resolution == LocationResolution.XA
    assert c.place_detail("pid-khong-co") is None  # ZERO_RESULTS không phải lỗi
    with pytest.raises(GoongError):
        c.place_detail("../../etc")


def test_reverse_street_result():
    fake = FakeGoong()
    out = _client(fake).reverse(13.0466, 109.2167)
    assert out[0].resolution == LocationResolution.SO_NHA
    assert out[0].uncertainty_m == 100
    assert out[0].commune_new == "Phú Hòa 1"
    assert out[0].commune_old == "Hòa Định Đông"
    assert fake.requests[0].url.params["latlng"] == "13.046600,109.216700"


def test_distance_matrix_cells():
    c = _client(FakeGoong())
    m = c.distance_matrix([(12.9, 109.2)], [(13.0, 109.2), (13.1, 109.3)])
    assert m == [[(13168, 1319), None]]
    with pytest.raises(GoongError) as ei:
        c.distance_matrix([(12.9, 109.2), (12.8, 109.1)], [(13.0, 109.2)])
    assert ei.value.code == "BAD_RESPONSE"


def _raise(exc):
    def handler(request):
        raise exc(f"lỗi giả khi gọi {request.url}", request=request)

    return handler


@pytest.mark.parametrize(
    ("handler", "code", "status"),
    [
        (
            lambda r: json_response({"error": {"code": "API_KEY_INVALID", "message": "bad"}}, 403),
            "API_KEY_INVALID",
            403,
        ),
        (
            lambda r: json_response({"error": {"code": "API_KEY_UNAUTHORIZED"}}, 403),
            "API_KEY_UNAUTHORIZED",
            403,
        ),
        (lambda r: httpx.Response(429, text="Too Many Requests"), "RATE_LIMITED", 429),
        (_raise(httpx.ReadTimeout), "TIMEOUT", None),
        (_raise(httpx.ConnectError), "NETWORK", None),
        (lambda r: httpx.Response(200, text=f"<html>{r.url}</html>"), "BAD_RESPONSE", 200),
        (lambda r: json_response({"status": "REQUEST_DENIED"}), "REQUEST_DENIED", 200),
        (lambda r: httpx.Response(502, text=str(r.url)), "HTTP_ERROR", 502),
    ],
)
def test_errors_are_mapped_and_never_leak_the_key(handler, code, status, caplog):
    caplog.set_level(logging.DEBUG)
    c = _client(handler)
    with pytest.raises(GoongError) as ei:
        c.geocode("Hòa Thịnh")
    err = ei.value
    assert err.code == code
    assert err.http_status == status
    for text in (str(err), repr(err), err.message_vi, caplog.text):
        assert FAKE_KEY not in text
        assert "goong.test" not in str(err)
    assert err.__context__ is None  # không xâu chuỗi ngoại lệ httpx (có URL chứa khóa)
    assert err.__cause__ is None
    assert err.fatal == (code in {"API_KEY_INVALID", "API_KEY_UNAUTHORIZED", "REQUEST_DENIED"})
    assert err.rate_limited == (code == "RATE_LIMITED")


def test_httpx_request_log_is_scrubbed(caplog):
    caplog.set_level(logging.DEBUG)
    _client(FakeGoong()).geocode("Hòa Thịnh")
    assert "HTTP Request" in caplog.text  # httpx ghi URL ở mức INFO...
    assert "api_key=***" in caplog.text  # ...nhưng khóa đã bị xóa
    assert FAKE_KEY not in caplog.text


def test_missing_key_and_repr():
    with pytest.raises(GoongError) as ei:
        GoongClient(SecretStr("   "))
    assert ei.value.code == "API_KEY_MISSING"
    c = _client(FakeGoong())
    assert FAKE_KEY not in repr(c)
    assert FAKE_KEY not in str(vars(c))


# ------------------------------------------------------------------ hồi quy sau phản biện
@pytest.mark.parametrize(
    ("call", "body"),
    [
        (lambda c: c.autocomplete("Hòa Thịnh"), {"status": "OK", "predictions": 5}),
        (lambda c: c.autocomplete("Hòa Thịnh"), {"status": "OK", "predictions": {"x": 1}}),
        (lambda c: c.geocode("Hòa Thịnh"), {"status": "OK", "results": "khong phai danh sach"}),
        (lambda c: c.reverse(12.9, 109.2), {"status": "OK", "results": 1}),
        (lambda c: c.distance_matrix([(12.9, 109.2)], [(13.0, 109.2)]), {"rows": 5}),
        (lambda c: c.distance_matrix([(12.9, 109.2)], [(13.0, 109.2)]), {"rows": [{"elements": 7}]}),
    ],
)
def test_malformed_bodies_become_bad_response(call, body):
    """Hồi quy: {"predictions": 5} từng thoát ra thành TypeError (API trả 500)."""
    with pytest.raises(GoongError) as ei:
        call(_client(lambda r: json_response(body)))
    assert ei.value.code == "BAD_RESPONSE"
    assert ei.value.trips_breaker


def test_matrix_status_is_case_insensitive():
    body = {
        "rows": [{"elements": [{"distance": {"value": 1000}, "duration": {"value": 90}, "status": "ok"}]}]
    }
    m = _client(lambda r: json_response(body)).distance_matrix([(12.9, 109.2)], [(13.0, 109.2)])
    assert m == [[(1000, 90)]]


def test_malformed_place_id_is_rejected_before_any_request():
    fake = FakeGoong()
    with pytest.raises(GoongError) as ei:
        _client(fake).place_detail("a.b/c")
    assert fake.requests == []
    assert not ei.value.sent
    assert not ei.value.trips_breaker


@pytest.mark.parametrize(
    ("handler", "trips"),
    [
        (lambda r: json_response({"status": "INVALID_REQUEST"}), False),  # mã địa điểm lạ
        (lambda r: json_response({"status": "NOT_FOUND"}), False),
        (lambda r: json_response({"error": {"code": "NOT_FOUND"}}, 404), False),
        (lambda r: httpx.Response(400, text="bad request"), False),
        (lambda r: httpx.Response(502, text="bad gateway"), True),
        (lambda r: httpx.Response(429, text="slow down"), True),
        (lambda r: json_response({"error": {"code": "API_KEY_INVALID"}}, 403), True),
        (_raise(httpx.ReadTimeout), True),
        (_raise(httpx.ConnectError), True),
    ],
)
def test_only_service_failures_trip_the_breaker(handler, trips):
    with pytest.raises(GoongError) as ei:
        _client(handler).place_detail("pid-bat-ky")
    assert ei.value.trips_breaker == trips


def test_last_quota_is_per_call_and_cleared_when_no_response():
    state = {"timeout": False}

    def handler(request):
        if state["timeout"]:
            raise httpx.ReadTimeout("quá giờ", request=request)
        return json_response(AUTOCOMPLETE_EMPTY, remaining=150)

    c = _client(handler)
    c.autocomplete("Hòa Thịnh")
    assert c.last_quota() == (150, 1000)
    state["timeout"] = True
    with pytest.raises(GoongError):
        c.autocomplete("Hòa Thịnh")
    assert c.last_quota() == (None, None)  # lượt quá giờ không có header: không trả số cũ
    assert c.quota_remaining == 150  # số gần nhất vẫn còn cho lệnh kiểm khóa


AUTOCOMPLETE_EMPTY = {"status": "OK", "predictions": []}
