"""cuunan-geo-check: in cấu hình, gọi thử qua máy chủ giả, mã thoát đúng, không bao giờ in khóa."""

import httpx
from pydantic import SecretStr

from cuunan.config import OperatingMode, Settings
from cuunan.geo.cli import main
from tests.goong_fixtures import FAKE_KEY, FakeGoong, forbid_network, json_response


def _settings(**kw) -> Settings:
    base = {
        "_env_file": None,
        "mode": OperatingMode.OFFLINE,
        "goong_base_url": "https://goong.test",
        "contact_key": SecretStr("khoa-lien-lac-kiem-thu"),  # F05: bắt buộc ở ONLINE
    }
    return Settings(**{**base, **kw})


def _one_by_one(request):
    if request.url.path == "/v2/distancematrix":
        cell = {"distance": {"value": 13168}, "duration": {"value": 1319}, "status": "OK"}
        return json_response({"rows": [{"elements": [cell]}]}, remaining=990)
    return None


def test_check_forces_live_even_offline_and_masks_key(capsys):
    fake = FakeGoong(_one_by_one)
    s = _settings(geo_provider="goong", goong_api_key=SecretStr(FAKE_KEY))
    code = main(["--matrix"], settings=s, transport=fake.transport())
    out = capsys.readouterr().out
    assert code == 0
    assert FAKE_KEY not in out
    assert f"đã đặt ({len(FAKE_KEY)} ký tự)" in out
    assert "bỏ qua CUUNAN_MODE=OFFLINE" in out
    assert "KHÔNG gọi trực tiếp" in out  # hệ thống chạy thật ở OFFLINE sẽ không gọi
    assert "Mỹ Xuân" in out
    assert "Xã Hòa Thịnh" in out
    assert "13.2 km" in out
    assert "KẾT QUẢ: OK" in out
    assert [r.url.path for r in fake.requests] == [
        "/v2/place/autocomplete",
        "/v2/place/detail",
        "/v2/distancematrix",
    ]
    assert fake.requests[0].url.params["input"] == "hoa thinh tay hoa"
    assert "X-RateLimit-Remaining): 990/1000" in out


def test_missing_key_exits_1_without_network(capsys):
    code = main([], settings=_settings(), transport=httpx.MockTransport(forbid_network))
    out = capsys.readouterr().out
    assert code == 1
    assert "chưa có khóa" in out
    assert "CUUNAN_GEO_PROVIDER chưa là goong" in out


def test_invalid_key_exits_1_with_hint_and_no_key(capsys):
    def bad(request):
        return json_response({"error": {"code": "API_KEY_INVALID", "message": "invalid"}}, 403)

    s = _settings(geo_provider="goong", goong_api_key=SecretStr(FAKE_KEY), mode=OperatingMode.ONLINE)
    code = main([], settings=s, transport=httpx.MockTransport(bad))
    out = capsys.readouterr().out
    assert code == 1
    assert "Khóa Goong không hợp lệ" in out
    assert "Gợi ý:" in out
    assert FAKE_KEY not in out
    assert "bỏ qua CUUNAN_MODE" not in out


def test_query_with_personal_data_is_refused(capsys):
    s = _settings(geo_provider="goong", goong_api_key=SecretStr(FAKE_KEY))
    code = main(
        ["--query", "bà Nguyễn Thị Lan 0900000123"], settings=s, transport=httpx.MockTransport(forbid_network)
    )
    assert code == 1
    assert "POL-007" in capsys.readouterr().out
