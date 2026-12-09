"""Đồ gá kiểm thử: thư mục dữ liệu tạm có đội và vùng ngập tổng hợp, đồng hồ điều khiển được."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from cuunan.config import LlmProvider, OperatingMode, Settings
from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor
from cuunan.service import CommandCenter

TZ = timezone(timedelta(hours=7))
T0 = datetime(2025, 11, 19, 21, 0, tzinfo=TZ)

TEAMS = [
    {
        "team_id": "doi-ca-no-1",
        "name": "Ca nô tình nguyện 1 (tổng hợp)",
        "mode": "ca_no",
        "capacity": 8,
        "skills": ["cuu_nan_duong_thuy"],
        "lat": 12.95,
        "lon": 109.27,
    },
    {
        "team_id": "doi-dan-quan-2",
        "name": "Dân quân xã 2 (tổng hợp)",
        "mode": "duong_bo",
        "capacity": 12,
        "skills": ["so_cuu"],
        "lat": 13.08,
        "lon": 109.29,
    },
]
# Vùng ngập tổng hợp phủ quanh tâm xã Hòa Thịnh (12.8896, 109.257)
FLOOD = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {"zone_id": "Z-TEST-1", "source": "synthetic", "depth_class": "1-2m"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [[109.22, 12.86], [109.30, 12.86], [109.30, 12.92], [109.22, 12.92], [109.22, 12.86]]
                ],
            },
        }
    ],
}


class Clock:
    def __init__(self, t: datetime = T0) -> None:
        self.t = t

    def __call__(self) -> datetime:
        return self.t

    def advance(self, **kw: float) -> datetime:
        self.t += timedelta(**kw)
        return self.t


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    ref = tmp_path / "data" / "reference"
    ref.mkdir(parents=True)
    (ref / "teams.json").write_text(json.dumps(TEAMS, ensure_ascii=False), encoding="utf-8")
    (ref / "flood_zones.geojson").write_text(json.dumps(FLOOD), encoding="utf-8")
    return tmp_path / "data"


@pytest.fixture
def settings(data_dir: Path, tmp_path: Path) -> Settings:
    # _env_file=None + giá trị tường minh: kiểm thử không bao giờ đọc backend/.env (có thể chứa khóa thật)
    return Settings(
        _env_file=None,
        mode=OperatingMode.OFFLINE,
        llm_provider=LlmProvider.NONE,
        data_dir=data_dir,
        state_dir=tmp_path / ".state",
        llm_cache_path=tmp_path / "cache" / "llm.json",
        operating_provinces=["Đắk Lắk"],
        geo_provider="none",
        goong_api_key=None,
        geo_cache_path=None,
        routing_provider="haversine",
    )


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def center(settings: Settings, clock: Clock) -> CommandCenter:
    return CommandCenter(settings, use_configured_client=False, clock=clock)


@pytest.fixture
def commander() -> Actor:
    return Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)


@pytest.fixture
def operator() -> Actor:
    return Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)


@pytest.fixture
def team_lead() -> Actor:
    return Actor(ActorKind.HUMAN, "doi-truong-c", Role.DOI_TRUONG)
