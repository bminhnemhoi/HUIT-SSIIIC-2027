"""Cấu hình bản đồ trực tuyến: mặc định tắt, đọc .env có BOM, không lộ khóa."""

from pydantic import SecretStr

from cuunan.config import OperatingMode, Settings

FAKE_KEY = "test-goong-key-not-real-0000000000000000"


def test_geo_defaults_are_offline_safe(tmp_path):
    s = Settings(_env_file=None, state_dir=tmp_path / ".state")
    assert s.geo_provider == "none"
    assert s.goong_api_key is None
    assert s.routing_provider == "haversine"
    assert s.geo_allow_coords_online is False
    assert s.geo_live_in_degraded is False
    assert s.geo_daily_limit == 800
    assert s.geo_cache_file == tmp_path / ".state" / "geo_cache.json"
    assert (
        s.model_copy(update={"state_dir": tmp_path / "x"}).geo_cache_file == tmp_path / "x" / "geo_cache.json"
    )
    assert s.goong_key_masked == "chưa đặt"


def test_env_file_with_bom_is_read(tmp_path, monkeypatch):
    for var in ("CUUNAN_MODE", "CUUNAN_GEO_PROVIDER", "CUUNAN_GOONG_API_KEY", "CUUNAN_CONTACT_KEY"):
        monkeypatch.delenv(var, raising=False)
    env = tmp_path / ".env"
    env.write_bytes(
        "﻿CUUNAN_MODE=ONLINE\nCUUNAN_GEO_PROVIDER=goong\nCUUNAN_CONTACT_KEY=khoa-lien-lac-kiem-thu\n".encode()
        + f"CUUNAN_GOONG_API_KEY={FAKE_KEY}\n".encode()
    )
    s = Settings(_env_file=env)
    assert s.mode == OperatingMode.ONLINE  # biến đầu tiên không bị BOM nuốt mất
    assert s.geo_provider == "goong"
    assert s.goong_api_key is not None
    assert s.goong_api_key.get_secret_value() == FAKE_KEY


def test_key_never_appears_in_repr_or_dump():
    s = Settings(_env_file=None, goong_api_key=SecretStr(FAKE_KEY))
    assert FAKE_KEY not in repr(s)
    assert FAKE_KEY not in s.model_dump_json()
    assert FAKE_KEY not in str(s.model_dump())
    assert s.goong_key_masked == f"đã đặt ({len(FAKE_KEY)} ký tự)"
