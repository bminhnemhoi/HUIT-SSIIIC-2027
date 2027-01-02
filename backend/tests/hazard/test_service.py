"""Dịch vụ gộp: nhãn nguồn, bản lưu, nguồn hỏng, chế độ, và quy tắc "không biết thì không được trả rỗng"."""

from datetime import UTC, datetime, timedelta

import httpx
import pytest
import shapely
from geographiclib.geodesic import Geodesic
from pydantic import ValidationError

from cuunan.config import OperatingMode
from cuunan.hazard.frames import BadBBoxError, frame_for, parse_bbox
from cuunan.hazard.http import Fetcher, SourceError
from cuunan.hazard.models import RainLayer, StormCollection, StormLayer
from cuunan.hazard.service import Entry, read_entry, write_entry
from tests.hazard.conftest import HIDDEN, RIVER, WET
from tests.hazard.fakes import DONG_HOA, NOW, tc_event

VN_BBOX = (102.0, 8.0, 110.0, 23.5)


def _get(service, bbox=DONG_HOA):
    return {layer.kind: layer for layer in service.layers(bbox).layers}


def _fresh(service, bbox=DONG_HOA):
    _get(service, bbox)
    service.wait()
    return _get(service, bbox)


def _covers(collection, point):
    shapes = [
        shapely.multipolygons([shapely.Polygon(r[0], r[1:]) for r in f.geometry.coordinates])
        for f in collection.features
    ]
    return any(s.contains(shapely.Point(*point)) for s in shapes)


def _geodesic_ha(polygons):
    total = 0.0
    for rings in polygons:
        for i, ring in enumerate(rings):
            poly = Geodesic.WGS84.Polygon()
            for lon, lat in ring[:-1]:
                poly.AddPoint(lat, lon)
            total += abs(poly.Compute()[2]) * (1 if i == 0 else -1)
    return total / 10_000


# ------------------------------------------------------------------ bình thường
def test_first_view_never_waits_and_says_unknown(make):
    layers = _get(make())
    assert list(layers) == ["flood", "rain", "storm", "river"]
    for layer in layers.values():
        assert (layer.status, layer.data, layer.fetched_at) == ("unavailable", None, None)
        assert "chưa biết" in layer.note_vi


def test_all_sources_live(make):
    layers = _fresh(make())
    assert {k: v.status for k, v in layers.items()} == dict.fromkeys(
        ("flood", "rain", "storm", "river"), "live"
    )
    for layer in layers.values():
        assert layer.fetched_at == NOW
        assert layer.source
        assert layer.licence
    rain = layers["rain"].data.features[0].properties
    assert (rain.past_24h_mm, rain.next_24h_mm, rain.next_24h_max_hour_mm) == (24.0, 24.0, 1.0)
    assert layers["rain"].observed_at is None  # dự báo, không phải quan sát
    assert layers["river"].data.features[0].properties.peak_m3s == 50


def test_flood_is_observed_water_minus_permanent_water_and_blind_spots(make):
    flood = _fresh(make())["flood"]
    assert flood.observed_at == NOW - timedelta(
        days=5
    )  # ảnh lệch khung hôm qua không được tính là đã quan sát
    assert _covers(flood.data, WET)
    assert not _covers(flood.data, RIVER)
    assert _covers(flood.coverage, RIVER)
    assert not _covers(flood.coverage, HIDDEN)  # radar không nhìn được: chưa biết, không phải khô
    # Lưới nguồn giãn khoảng 7% ở Việt Nam, nên diện tích phải đo trên mặt đất chứ không đếm điểm ảnh
    (feature,) = flood.data.features
    assert feature.properties.area_ha == pytest.approx(_geodesic_ha(feature.geometry.coordinates), rel=0.01)
    assert "không có độ sâu" in flood.note_vi


def test_views_share_one_download_per_frame(make, sources):
    service = make()
    _fresh(service)
    n = len(sources.calls)
    for _ in range(5):
        _get(service, (109.21, 12.86, 109.41, 13.11))  # khung hơi lệch, cùng khung chuẩn
    service.wait()
    assert len(sources.calls) == n


# ------------------------------------------------------------------ vùng không quan sát
def test_area_without_any_scene_is_unknown_not_dry(make, sources):
    sources.scenes = []
    flood = _fresh(make())["flood"]
    assert (flood.status, flood.data, flood.coverage) == ("unavailable", None, None)
    assert flood.fetched_at == NOW
    assert "chưa biết" in flood.note_vi


def test_view_inside_a_blind_spot_is_unknown(make):
    lon, lat = HIDDEN
    flood = _fresh(make(), (lon - 0.002, lat - 0.002, lon + 0.002, lat + 0.002))["flood"]
    assert (flood.status, flood.data) == ("unavailable", None)


def test_missing_hours_and_empty_cells_are_unknown(make, sources):
    sources.rain = lambda hour: None if hour == 3 else 1.0
    sources.river = None
    layers = _fresh(make())
    rain = layers["rain"].data.features[0].properties
    assert (rain.past_24h_mm, rain.next_24h_mm) == (None, 24.0)
    assert (layers["river"].status, layers["river"].data) == ("unavailable", None)


# ------------------------------------------------------------------ nguồn hỏng, bản cũ
@pytest.mark.parametrize(
    ("host", "kind"),
    [
        ("stac.eodc.eu", "flood"),
        ("data.eodc.eu", "flood"),
        ("api.open-meteo.com", "rain"),
        ("www.gdacs.org", "storm"),
        ("flood-api.open-meteo.com", "river"),
    ],
)
def test_one_broken_source_does_not_break_the_others(make, sources, host, kind):
    sources.down = {host}
    layers = _fresh(make())
    assert layers[kind].status == "unavailable"
    assert layers[kind].data is None
    assert all(v.status == "live" for k, v in layers.items() if k != kind)


def test_stale_copy_is_served_as_cached_with_its_real_time(make, sources, wall):
    service = make()
    _fresh(service)
    sources.down = {"stac.eodc.eu", "api.open-meteo.com", "www.gdacs.org", "flood-api.open-meteo.com"}
    wall.t = NOW + timedelta(hours=9)
    layers = _fresh(service)
    for layer in layers.values():
        assert layer.status == "cached"
        assert layer.fetched_at == NOW
        assert "Bản lưu lúc 21:05 ngày 22/12/2026" in layer.note_vi
    assert layers["flood"].data.features


def test_failed_source_is_not_hammered_then_recovers(make, sources, wall):
    sources.down = {"api.open-meteo.com"}
    service = make()
    for _ in range(4):
        _fresh(service)
    assert sources.calls.count("api.open-meteo.com") == 1
    sources.down = set()
    wall.t += timedelta(minutes=6)
    assert _fresh(service)["rain"].status == "live"


def test_cache_survives_restart_and_corrupt_file_is_ignored(make, settings, sources):
    _fresh(make())
    folder = settings.state_dir / "hazard_cache"
    (folder / f"rain_{frame_for(DONG_HOA).key}.json").write_text("{hỏng", encoding="utf-8")
    sources.calls.clear()
    layers = _get(make([OperatingMode.OFFLINE]))
    assert layers["flood"].status == "cached"
    assert layers["rain"].status == "unavailable"
    assert sources.calls == []


def test_daily_limit_stops_calls_before_the_network(make, sources):
    layers = _fresh(make(hazard_open_meteo_daily_limit=20))
    assert layers["rain"].status == "live"  # 9 điểm
    assert layers["river"].status == "unavailable"  # 100 điểm: vượt trần
    assert "flood-api.open-meteo.com" not in sources.calls


# ------------------------------------------------------------------ bão
def test_no_storm_is_a_known_empty_answer(make):
    storm = _fresh(make())["storm"]
    assert (storm.status, storm.data.features) == ("live", [])
    assert "không ghi nhận cơn bão nào" in storm.note_vi


def test_empty_storm_list_from_source_is_treated_as_failure(make, sources):
    sources.events = []  # GDACS trả rỗng khi hỏi sai: không được đọc thành "không có bão"
    assert _fresh(make())["storm"].status == "unavailable"


def test_storm_query_asks_for_every_alert_level(make, sources):
    _fresh(make())
    query = next(r.url.params for r in sources.requests if r.url.host == "www.gdacs.org")
    assert query["alertlevel"] == "Green;Orange;Red"


def test_active_storm_near_vietnam_with_track(make, sources):
    seen = NOW - timedelta(hours=8)
    sources.events += [
        tc_event("GAN-26", 113.0, 14.0, current=True, todate=seen),
        tc_event("XA-26", -147.0, -10.0, current=True, todate=seen),
        tc_event("TAN-26", 112.0, 14.0, current=False, todate=seen),
    ]
    disc = lambda x, y: {  # noqa: E731
        "type": "Polygon",
        "coordinates": [[[x, y], [x + 0.1, y], [x + 0.1, y + 0.1], [x, y + 0.1], [x, y]]],
    }
    part = lambda cls, label, geom, **p: {  # noqa: E731
        "geometry": geom,
        "properties": {"Class": cls, "polygonlabel": label, **p},
    }
    line = {"type": "LineString", "coordinates": [[113.0, 14.0], [110.0, 13.5]]}
    sources.track = {
        "features": [
            part("Line_Line_0", "TS", line, forecast=True),
            part("Point_Polygon_Point_0", "22/12 06:00 UTC", disc(113.0, 14.0)),
            part("Point_Polygon_Point_1", "23/12 06:00 UTC", disc(110.0, 13.5)),
            part("Poly_Cones", "Uncertainty Cones", disc(110.0, 13.0)),
            part("Poly_Green", "60 km/h", disc(113.0, 14.0)),
        ]
    }
    storm = _fresh(make())["storm"]
    assert {f.properties.name for f in storm.data.features} == {"GAN-26"}
    assert "GAN-26" in storm.note_vi
    assert storm.observed_at == datetime(2026, 12, 22, 6, 5, tzinfo=UTC)
    points = [f.properties for f in storm.data.features if f.properties.part == "position"]
    assert [(p.at.day, p.forecast, p.max_wind_kmh) for p in points] == [(22, False, 120), (23, True, 120)]
    assert [f.properties.strength for f in storm.data.features if f.properties.part == "track"] == ["TS"]


def test_storm_is_kept_when_its_track_cannot_be_read(make, sources):
    sources.events.append(tc_event("GAN-26", 113.0, 14.0, current=True, todate=NOW - timedelta(hours=8)))
    (only,) = _fresh(make())["storm"].data.features
    assert only.geometry.coordinates == (113.0, 14.0)


# ------------------------------------------------------------------ chế độ
@pytest.mark.parametrize("mode", [OperatingMode.OFFLINE, OperatingMode.DEGRADED])
def test_no_network_outside_online_mode(make, sources, mode):
    layers = _fresh(make([mode]))
    assert sources.calls == []
    assert all(v.status == "unavailable" and v.data is None for v in layers.values())


def test_live_switch_off_means_no_network(make, sources):
    _fresh(make(hazard_live=False))
    assert sources.calls == []


def test_offline_uses_the_snapshot_and_falls_back_to_the_national_one(make, settings, sources):
    folder = settings.data_dir / "reference" / "hazard_snapshot"
    entry = Entry(kind="storm", frame="ca-nuoc", fetched_at=NOW, storm=StormCollection(features=[]))
    write_entry(folder, entry)
    storm = _get(make([OperatingMode.OFFLINE]))["storm"]
    assert (storm.status, storm.fetched_at) == ("cached", NOW)
    assert storm.note_vi.startswith("Bản lưu lúc 21:05")
    assert sources.calls == []


def test_going_offline_mid_session_downgrades_live_to_cached(make, sources):
    mode = [OperatingMode.ONLINE]
    service = make(mode)
    _fresh(service)
    n = len(sources.calls)
    mode[0] = OperatingMode.OFFLINE
    assert {v.status for v in _fresh(service).values()} == {"cached"}
    assert len(sources.calls) == n


def test_repo_snapshot_loads_for_dong_hoa_and_the_whole_country(settings):
    from cuunan.config import REPO_ROOT

    folder = REPO_ROOT / "data" / "reference" / "hazard_snapshot"
    for kind in ("flood", "rain", "river", "storm"):
        assert read_entry(folder, kind, "ca-nuoc") is not None
        if kind != "storm":
            assert read_entry(folder, kind, frame_for(DONG_HOA).key) is not None


def test_snapshot_file_round_trips_missing_values(make, settings):
    river = _fresh(make())["river"]
    assert river.data.features[0].properties.name is None  # ô không tên phải đọc lại được
    again = read_entry(settings.state_dir / "hazard_cache", "river", frame_for(DONG_HOA).key)
    assert again is not None
    assert again.river is not None
    assert river.data.features[0] in again.river.features


# ------------------------------------------------------------------ khung, tải, mô hình
def test_wide_view_uses_the_national_frame():
    assert frame_for(VN_BBOX).key == "ca-nuoc"
    assert frame_for(DONG_HOA).bbox == (109.0, 12.75, 109.5, 13.25)


@pytest.mark.parametrize(
    "raw", ["", "1,2,3", "a,b,c,d", "109.4,12,109.2,13", "nan,12,109,13", "-10,40,5,55", "102,8,130,23"]
)
def test_bad_bbox(raw):
    with pytest.raises(BadBBoxError):
        parse_bbox(raw)


def _fetcher(handler, allowed=True):
    return Fetcher(allowed=lambda: allowed, transport=httpx.MockTransport(handler))


def test_download_guards():
    big = _fetcher(lambda r: httpx.Response(200, content=b"x" * 2000))
    with pytest.raises(SourceError, match="dung lượng"):
        big.get("https://data.eodc.eu/a.tif", max_bytes=1000)
    for url in (
        "https://evil.test/a.tif",
        "http://data.eodc.eu/a.tif",
    ):  # địa chỉ tệp đến từ danh mục của nguồn
        with pytest.raises(SourceError, match="nguồn đã khai"):
            big.get(url, max_bytes=5000)
    with pytest.raises(SourceError, match="HTTP 200"):  # máy chủ bỏ qua Range thì không đọc nhầm phần đầu tệp
        big.get("https://data.eodc.eu/a.tif", max_bytes=5000, byte_range=(500, 600))
    with pytest.raises(SourceError, match="chế độ"):
        _fetcher(lambda r: httpx.Response(200), allowed=False).get("https://data.eodc.eu/a.tif", max_bytes=1)

    def timeout(request):
        raise httpx.ReadTimeout("quá giờ", request=request)

    with pytest.raises(SourceError, match="ReadTimeout"):
        _fetcher(timeout).get("https://data.eodc.eu/a.tif", max_bytes=1)


def test_model_refuses_empty_answer_for_unknown_and_bad_coordinates():
    base = {"source": "x", "licence": "x", "observed_at": None, "note_vi": "x"}
    with pytest.raises(ValidationError):
        StormLayer(**base, status="unavailable", fetched_at=None, data=StormCollection(features=[]))
    with pytest.raises(ValidationError):
        StormLayer(**base, status="live", fetched_at=NOW, data=None)
    rain = {"valid_from": NOW, "past_24h_mm": 1, "next_24h_mm": 1, "next_24h_max_hour_mm": 1}
    bad = {"features": [{"geometry": {"coordinates": [200, 10]}, "properties": rain}]}
    with pytest.raises(ValidationError):
        RainLayer(**base, status="live", fetched_at=NOW, data=bad)
