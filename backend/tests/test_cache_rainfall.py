"""Công cụ ``data/tools/cache_rainfall.py`` (F10 T032) và tệp mưa thật ``data/reference/rainfall_s1.json``.

Mạng được thay bằng một hàm trả dữ liệu dựng, theo đúng dạng Open-Meteo trả về cho nhiều tọa độ.
"""

from __future__ import annotations

import importlib.util
import json
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from pathlib import Path
from types import ModuleType
from urllib.parse import parse_qs, urlsplit

import pytest

from cuunan.config import get_settings
from cuunan.fusion.rain import RainCache

REPO = Path(__file__).resolve().parents[2]
CACHE = REPO / "data" / "reference" / "rainfall_s1.json"
NOW = datetime(2026, 12, 31, 9, tzinfo=UTC)


def _tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "cache_rainfall", REPO / "data" / "tools" / "cache_rainfall.py"
    )
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = _tool()
PLACES = [
    {"code": "22276", "lat": 12.8896, "lon": 109.257},
    {"code": "22285", "lat": 12.8858, "lon": 109.158},
]


def _hours() -> list[datetime]:
    first = datetime(2025, 11, 18, tzinfo=UTC)
    return [first + timedelta(hours=h) for h in range(96)]


def _reply(amount=lambda k, hour: 0.0, places=PLACES, **over) -> list[dict]:
    return [
        {
            "latitude": p["lat"] + 0.01,
            "longitude": p["lon"] - 0.01,
            "utc_offset_seconds": 0,
            "hourly_units": {"time": "iso8601", "precipitation": "mm"},
            "hourly": {
                "time": [f"{h:%Y-%m-%dT%H:%M}" for h in _hours()],
                "precipitation": [amount(k, h) for h in _hours()],
            },
            **over,
        }
        for k, p in enumerate(places)
    ]


def test_an_hour_is_counted_in_the_window_it_fell_in():
    """Mốc 11:00 UTC là mưa từ 10:00 đến 11:00 UTC, tức 17:00 đến 18:00 giờ Việt Nam: thuộc khoảng 12:00 đến 18:00."""
    stamp = datetime(2025, 11, 19, 11, tzinfo=UTC)
    cache = tool.build(PLACES, lambda _: _reply(lambda k, h: 7.0 if k == 0 and h == stamp else 0.0), NOW)
    wet = [r for r in cache["communes"]["22276"] if r["mm"]]
    assert [(r["start"], r["end"], r["mm"]) for r in wet] == [
        ("2025-11-19T12:00:00+07:00", "2025-11-19T18:00:00+07:00", 7.0)
    ]
    assert not any(r["mm"] for r in cache["communes"]["22285"])  # số của xã nào ở đúng xã đó


def test_windows_cover_three_local_days_without_gap(tmp_path):
    cache = tool.build(PLACES, lambda _: _reply(lambda k, h: 1.5), NOW)
    rows = cache["communes"]["22276"]
    assert len(rows) == 12
    assert rows[0]["start"] == "2025-11-19T00:00:00+07:00"
    assert rows[-1]["end"] == "2025-11-22T00:00:00+07:00"
    assert all(a["end"] == b["start"] for a, b in pairwise(rows))
    assert {r["mm"] for r in rows} == {9.0}
    tool.write(cache, tmp_path / "mua.json")
    loaded = RainCache.load(tmp_path / "mua.json", threshold_mm=8.0)  # đúng dạng máy chủ đọc
    assert loaded.synthetic is False
    assert loaded.over_threshold("22276", datetime(2025, 11, 20, 3, tzinfo=UTC)) is not None


@pytest.mark.parametrize(
    ("reply", "why"),
    [
        (_reply(lambda k, h: None if h == datetime(2025, 11, 20, 5, tzinfo=UTC) else 1.0), "thiếu số mưa"),
        (_reply(places=PLACES[:1]), "hỏi 2 xã nhưng nhận 1"),
        (_reply(utc_offset_seconds=25200), "múi giờ"),
        (_reply(hourly_units={"precipitation": "inch"}), "đơn vị"),
        (_reply(latitude=10.0), "quá xa tâm xã"),
    ],
)
def test_incomplete_data_is_an_error_not_a_guess(reply, why):
    with pytest.raises(tool.SourceError, match=why):
        tool.build(PLACES, lambda _: reply, NOW)


def test_a_broken_network_writes_nothing(tmp_path, capsys):
    def down(_url: str):
        raise tool.SourceError("không gọi được Open-Meteo: mất mạng")

    out = tmp_path / "mua.json"
    assert tool.main(["--out", str(out)], fetch=down) == 1
    assert not out.exists()
    assert "Không ghi tệp mưa" in capsys.readouterr().err


def test_the_request_carries_only_commune_centres_and_dates():
    asked = parse_qs(urlsplit(tool.request_url(tool.communes_of())).query)
    assert set(asked) == {"latitude", "longitude", "start_date", "end_date", "hourly", "timezone"}
    centres = {
        tuple(c["new_centroid"]) for c in json.loads(tool.SCENARIO.read_text(encoding="utf-8"))["communes"]
    }
    sent = set(
        zip(
            map(float, asked["latitude"][0].split(",")),
            map(float, asked["longitude"][0].split(",")),
            strict=True,
        )
    )
    assert sent == centres  # tâm xã đã công bố, không phải vị trí của hộ hay sự vụ nào


# ------------------------------------------------------------------ tệp đã lưu
def test_the_stored_file_loads_and_says_where_it_comes_from():
    raw = json.loads(CACHE.read_text(encoding="utf-8"))
    cache = RainCache.load(CACHE, threshold_mm=get_settings().rain_threshold_mm)
    assert cache.synthetic is False
    assert cache.licence == "CC-BY-4.0"
    assert "https://open-meteo.com/" in cache.attribution  # nơi cấp đòi liên kết cạnh chỗ hiện số
    assert "không phải trạm đo" in cache.provider
    codes = {c["ward_code"] for c in json.loads(tool.SCENARIO.read_text(encoding="utf-8"))["communes"]}
    assert set(cache.communes) == codes
    assert raw["source_url"] == tool.request_url(tool.communes_of())
    for rows in cache.communes.values():
        assert rows[0].start <= datetime.fromisoformat("2025-11-19T18:00:00+07:00")
        assert rows[-1].end >= datetime.fromisoformat("2025-11-21T06:00:00+07:00")
