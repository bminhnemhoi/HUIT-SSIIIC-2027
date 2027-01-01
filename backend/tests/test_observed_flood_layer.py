"""Lớp ngập vệ tinh thật EMSR848 trong hệ thống (F10 T030, T035; F11 T032; AC-F10-01, AC-F10-15, AC-F10-16).

Ba phần: luật của lớp quan trắc trên lớp nhỏ tự dựng; tệp thật và phạm vi dùng của nó (chỉ S1); S1 phát lại với tệp thật so
với lớp tổng hợp, chỉ bộ quy tắc.
"""

from __future__ import annotations

import json
import random
import time
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from pathlib import Path

import pytest
import shapely

from cuunan.config import get_settings
from cuunan.domain.enums import (
    ActorKind,
    EvidenceType,
    Hazard,
    LocationResolution,
    Priority,
    Role,
    Vulnerable,
)
from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.domain.models import ClosureLayer, ClosurePolygon
from cuunan.domain.planar import project, ring_self_intersects, segments_intersect
from cuunan.domain.state_machine import Actor
from cuunan.fusion import evidence_for_report
from cuunan.fusion.evidence import flood_image_note, refresh_zone_evidence
from cuunan.geo import FloodLayer
from cuunan.geo.closures import access_point, containing, crosses, layer_from_flood_geojson
from cuunan.geo.coords import haversine_m
from cuunan.replay import ReplayRunner, evaluate, load_scenario
from cuunan.replay.evaluate import _lower_than_gold
from cuunan.replay.scenario import settings_for
from cuunan.service import CommandCenter
from cuunan.triage import ZONE_BASIS_RULES
from tests.conftest import T0
from tests.test_household_review import hh, load
from tests.test_triage import _inc, _run

S1, S3, S5 = "S1-dong-dak-lak-2025-11", "S3-lu-mien-trung-2025-10", "S5-anh-kem-tin-2025-11"
DATA = get_settings().data_dir
REAL = DATA / "reference" / "flood_zones_emsr848.geojson"
SATELLITE = "copernicus_emsr848_aoi17_sentinel1"

# ------------------------------------------------------------------ lớp nhỏ tự dựng
TAKEN = T0 + timedelta(hours=10)
POND = [[109.25, 12.88], [109.26, 12.88], [109.26, 12.90], [109.25, 12.90], [109.25, 12.88]]
ISLAND = [[109.254, 12.888], [109.256, 12.888], [109.256, 12.892], [109.254, 12.892], [109.254, 12.888]]
COVER = [[109.20, 12.80], [109.40, 12.80], [109.40, 13.00], [109.20, 13.00], [109.20, 12.80]]
WET, ON_ISLAND = (12.89, 109.252), (12.89, 109.255)
NEAR, FAR = (12.89, 109.27), (12.89, 109.35)  # cách mép nước khoảng 1,1 km và 9,8 km
NO_IMAGE = (12.89, 109.50)


def _small(tmp_path: Path, **kw) -> FloodLayer:
    props = {
        "zone_id": "Z-1",
        "source": SATELLITE,
        "source_type": "quan_trac",
        "provider": "Copernicus EMS EMSR848, Sentinel-1",
        "captured_at": TAKEN.isoformat(),
        "attribution": "Câu ghi công",
    }
    layer = {
        "type": "FeatureCollection",
        "coverage": {"type": "Polygon", "coordinates": [COVER]},
        "features": [
            {
                "type": "Feature",
                "properties": props,
                "geometry": {"type": "Polygon", "coordinates": [POND, ISLAND]},
            }
        ],
    }
    path = tmp_path / "nho.geojson"
    path.write_text(json.dumps(layer), encoding="utf-8")
    return FloodLayer.load(path, **kw)


def _told(at: tuple[float, float], resolution=LocationResolution.TOA_DO, *, when=T0, radius=None, lost=False):
    """Sự vụ một tin ở điểm ``at``: người già, không nhắc gì tới nước."""
    inc = _inc([Hazard.KHAC], [Vulnerable.NGUOI_GIA])
    loc = inc.location.model_copy(
        update={"lat": at[0], "lon": at[1], "resolution": resolution, "uncertainty_radius_m": radius}
    )
    req = inc.requests[0].model_copy(update={"location": loc, "received_at": when, "contact_lost": lost})
    return inc.model_copy(update={"requests": [req], "location": loc, "evidence": []}), req


def _zone_of(inc, req, layer, now=T0):
    found = [e for e in evidence_for_report(inc, req, layer, now) if e.type == EvidenceType.VUNG_NGAP]
    return found[0] if found else None


def test_a_dry_island_inside_the_water_is_dry(tmp_path):
    layer = _small(tmp_path)
    assert layer.zone_at(*WET) is not None
    assert layer.zone_at(*ON_ISLAND) is None


@pytest.mark.parametrize(
    ("hours", "speaks", "words"),
    [
        (-47, True, "ảnh chụp sau tin 47 giờ"),
        (0, True, "ảnh chụp trước tin chưa tới 1 giờ"),
        (47, True, "ảnh chụp trước tin 47 giờ"),
        (49, False, ""),
        (-49, False, ""),
    ],
)
def test_an_image_speaks_only_of_reports_close_in_time(tmp_path, hours, speaks, words):
    layer, when = _small(tmp_path), TAKEN + timedelta(hours=hours)
    inc, req = _told(WET, when=when)
    zone = _zone_of(inc, req, layer, now=when)
    assert (zone is not None) is speaks
    if speaks:
        assert words in zone.detail  # người trực thấy ảnh có trước hay có sau tin
    else:
        note = flood_image_note(inc, layer) or ""
        assert "quá 48 giờ" in note
        assert "Chưa biết ở đây có ngập hay không" in note


def test_the_time_limit_comes_from_the_settings(settings, tmp_path):
    path = _small(tmp_path).path
    center = CommandCenter(
        settings.model_copy(update={"flood_layer_file": path, "flood_image_max_gap_h": 5.0}),
        use_configured_client=False,
    )
    assert center.flood.max_gap == timedelta(hours=5)
    assert center.flood.zone_at(*WET, T0) is None  # ảnh chụp 10 giờ sau tin


def test_pinning_does_not_refresh_an_image_too_old_for_the_report(tmp_path):
    """Ghim vị trí nhiều ngày sau vẫn tính theo giờ của tin, không theo giờ bấm ghim."""
    layer = _small(tmp_path)
    inc, _ = _told(WET, when=T0)
    refresh_zone_evidence(inc, layer, T0 + timedelta(days=9), "vị trí ghim")
    assert [e.type for e in inc.evidence if e.active] == [EvidenceType.VUNG_NGAP]
    old, _ = _told(WET, when=TAKEN + timedelta(days=9))
    refresh_zone_evidence(old, layer, TAKEN, "vị trí ghim")
    assert old.evidence == []


# ------------------------------------------------------------------ vị trí gần đúng
def test_water_within_the_uncertainty_is_noted_but_never_counted(tmp_path):
    layer = _small(tmp_path)
    inc, req = _told(NEAR, LocationResolution.XA, radius=3000.0)
    zone = _zone_of(inc, req, layer)
    assert zone is not None
    assert zone.weight == 0.0  # tâm xã không xác nhận được hộ nào
    assert not zone.illustrative
    assert "Vị trí mới biết trong khoảng 3,0 km" in zone.detail
    assert "cách điểm đang ghim 1,1 km" in zone.detail
    assert "nằm trong vùng ngập" not in zone.detail
    inc, req = _told(FAR, LocationResolution.XA, radius=3000.0)  # nước ở xa hơn sai số
    assert _zone_of(inc, req, layer) is None


def test_a_pinned_dry_point_gets_no_credit_from_water_nearby(tmp_path):
    """Nhà cách mép nước 50 m, tọa độ sai số 90 m: vẫn là một điểm đã biết và điểm đó khô."""
    layer = _small(tmp_path)
    inc, req = _told((12.89, 109.26 + 50 / 108_500), LocationResolution.TOA_DO, radius=90.0)
    assert _zone_of(inc, req, layer) is None


def test_lost_contact_near_water_stays_p1_and_says_the_basis_is_weak(tmp_path):
    """Lỗi lớp thật lộ ra ở tin S1-0040: tâm xã Hòa Thịnh khô trên ảnh, nên cụ 90 tuổi mất liên lạc tụt từ P1 xuống P2."""
    layer = _small(tmp_path)
    inc, req = _told(NEAR, LocationResolution.XA, radius=3000.0, lost=True)
    inc.evidence = evidence_for_report(inc, req, layer, T0)
    decision = _run(inc)
    assert decision.category == Priority.P1
    assert "R_VUNG_NGAP_GAN_DUNG" in decision.rule_hits
    assert "gọi lại xác minh" in decision.rationale_vi
    assert "minh họa" not in decision.rationale_vi  # ảnh thật, không được gọi là minh họa

    pinned, req = _told(WET, lost=True)
    pinned.evidence = evidence_for_report(pinned, req, layer, T0)
    decision = _run(pinned)
    assert decision.category == Priority.P1
    assert not ZONE_BASIS_RULES & set(decision.rule_hits)  # điểm ghim đúng trong nước: căn cứ đủ mạnh

    dry, req = _told(FAR, LocationResolution.XA, radius=3000.0, lost=True)
    dry.evidence = evidence_for_report(dry, req, layer, T0)
    assert _run(dry).category != Priority.P1


# ------------------------------------------------------------------ "không có ảnh" khác "không ngập"
@pytest.mark.parametrize(
    ("at", "says"),
    [
        (NO_IMAGE, "Không có ảnh vệ tinh ở vị trí này"),
        (FAR, "không thấy nước ở vị trí này"),
        (ON_ISLAND, "không thấy nước ở vị trí này"),
    ],
)
def test_no_evidence_is_explained_and_never_reads_as_dry(tmp_path, at, says):
    layer = _small(tmp_path)
    inc, req = _told(at)
    inc.evidence = evidence_for_report(inc, req, layer, T0)
    assert not any(e.type == EvidenceType.VUNG_NGAP for e in inc.evidence)
    note = flood_image_note(inc, layer)
    assert note is not None
    assert says in note
    assert "không ngập" not in note.replace("có ngập hay không", "")
    assert "vẫn có thể đang ngập" in note or "Chưa biết" in note


def test_the_note_stays_silent_when_it_has_nothing_to_add(tmp_path, center):
    layer = _small(tmp_path)
    wet, req = _told(WET)
    wet.evidence = evidence_for_report(wet, req, layer, T0)
    assert flood_image_note(wet, layer) is None  # đã có bằng chứng
    nowhere, _ = _told(WET)
    nowhere.location = nowhere.location.model_copy(update={"lat": None, "lon": None})
    assert flood_image_note(nowhere, layer) is None
    far, _ = _told(NO_IMAGE)
    assert flood_image_note(far, center.flood) is None  # lớp tổng hợp không phải ảnh, không được nói như ảnh


# ------------------------------------------------------------------ hình học của lớp nhiều vùng, nhiều đỉnh
def _naive_self_intersects(ring) -> bool:
    edges = list(pairwise(ring))
    n = len(edges)
    return any(
        segments_intersect(*edges[i], *edges[j])
        for i in range(n)
        for j in range(i + 1, n)
        if j != i + 1 and not (i == 0 and j == n - 1)
    )


def test_the_fast_self_intersection_check_agrees_with_checking_every_pair():
    rng, seen = random.Random(7), set()
    for _ in range(400):
        n = rng.randint(3, 9)
        pts = [(float(rng.randint(0, 6)), float(rng.randint(0, 6))) for _ in range(n)]
        ring = [*pts, pts[0]]
        want = _naive_self_intersects(ring)
        assert ring_self_intersects(ring) is want, ring
        seen.add(want)
    assert seen == {True, False}


def test_the_waiting_point_is_clear_of_every_piece_of_water():
    """Vùng ngập thật vỡ thành mảnh sát nhau: lùi 30 m khỏi mảnh này không được rơi vào mảnh kia."""

    def block(west_m: float, east_m: float) -> list[tuple[float, float]]:
        lon = [109.25 + m / 108_500 for m in (west_m, east_m)]
        return [(lon[0], 12.88), (lon[1], 12.88), (lon[1], 12.90), (lon[0], 12.90), (lon[0], 12.88)]

    pieces = [
        ClosurePolygon(closure_id=name, kind="vung_ngap", rings=[block(*span)], source="t")
        for name, span in {"gần": (0, 200), "xa": (220, 600)}.items()
    ]
    layer = ClosureLayer.build("t", pieces, flood_source_version="t", created_at=T0)
    dest, origin = (12.89, 109.25 + 400 / 108_500), (12.89, 109.24)
    point = access_point(layer, origin, dest)
    assert point is not None
    assert not crosses(layer, [point], tol_m=25)
    assert haversine_m(*point, 12.89, 109.25) == pytest.approx(
        30, abs=5
    )  # trước mảnh gần, không phải khe 20 m


# ------------------------------------------------------------------ tệp thật
@pytest.fixture(scope="module")
def real() -> FloodLayer:
    return FloodLayer.load(REAL)


@pytest.fixture(scope="module")
def real_json() -> dict:
    return json.loads(REAL.read_text(encoding="utf-8"))


def test_the_stored_layer_is_small_valid_and_credited(real, real_json):
    assert REAL.stat().st_size < 1_000_000
    shapes = [shapely.geometry.shape(f["geometry"]) for f in real_json["features"]]
    assert all(s.is_valid and s.geom_type == "Polygon" for s in shapes)
    assert sum(len(s.interiors) for s in shapes) > 100  # lỗ khô được giữ
    assert real_json["simplify"]["max_shift_m"] <= real_json["position_rmse_m"]
    assert len({f["properties"]["zone_id"] for f in real_json["features"]}) == len(shapes)
    for zone in real.zones:
        assert not zone.illustrative
        assert zone.source == SATELLITE  # không có ảnh thương mại
        assert zone.depth_class is None
        assert "Liên minh châu Âu" in (zone.attribution or "")
        assert "Copernicus Emergency Management Service" in (zone.attribution or "")
    assert real.captured_at == datetime(2025, 11, 20, 22, 36, tzinfo=UTC)


def test_the_stored_layer_answers_the_three_ways(real):
    """Ngập, có ảnh mà không thấy nước, và không có ảnh."""
    assert real.zone_at(13.043303, 109.24747) is not None  # tâm xã Phú Hòa 1
    bridge = (13.0835, 109.3060)  # lòng sông ở cầu Đà Rằng: nước thường ngày, nơi cấp đã trừ
    assert real.covers(*bridge)
    assert real.zone_at(*bridge) is None
    assert not real.covers(13.391, 109.094)  # tâm xã Đồng Xuân: ngoài ảnh
    assert real.zone_at(13.391, 109.094) is None
    assert real.water_within(13.391, 109.094, 50_000) is None  # ngoài ảnh thì không nói gì, dù bán kính lớn


def test_closure_checks_on_the_real_layer_agree_with_measuring_every_zone(real_json):
    layer = layer_from_flood_geojson(real_json, "t", created_at=T0)
    assert len(layer.polygons) == len(real_json["features"])
    assert all(p.captured_at is not None for p in layer.polygons)
    lat0 = layer.polygons[0].rings[0][0][1]
    zones = [
        shapely.Polygon(rings[0], rings[1:])
        for rings in (
            [[project(lat, lon, lat0) for lon, lat in ring] for ring in p.rings] for p in layer.polygons
        )
    ]
    rng, answers = random.Random(11), set()
    for _ in range(80):
        lat, lon = rng.uniform(12.85, 13.18), rng.uniform(109.05, 109.40)
        line = [(lat, lon), (lat + rng.uniform(-0.01, 0.01), lon + rng.uniform(-0.01, 0.01))]
        flat = shapely.LineString([project(*p, lat0) for p in line])
        nearest = min(z.distance(flat) for z in zones)
        want = nearest <= 5.0
        assert crosses(layer, line, tol_m=5.0) is want, line
        assert crosses(layer, line, tol_m=nearest + 1) is True, line  # dung sai được tính tới từng mét
        assert nearest <= 1 or crosses(layer, line, tol_m=nearest - 1) is False, line
        inside = containing(layer, lat, lon)
        assert (inside is not None) is any(z.intersects(shapely.Point(flat.coords[0])) for z in zones)
        answers.add(want)
    assert answers == {True, False}


@pytest.mark.perf
def test_the_real_layer_is_quick_enough_for_the_console(real_json):
    """[Mục tiêu], đặt rộng cho máy yếu. Trước khi có chỉ mục, riêng việc dựng lớp chặn mất khoảng 20 giây."""
    started = time.perf_counter()
    layer = layer_from_flood_geojson(real_json, "t", created_at=T0)
    route = [(12.85 + k * 0.001, 109.10 + k * 0.001) for k in range(300)]
    for _ in range(50):
        crosses(layer, route)
        access_point(layer, (13.09, 109.30), (13.0296, 109.176))
    took = time.perf_counter() - started
    print(f"dựng lớp chặn và 50 lượt hỏi: {took * 1000:.0f} ms")
    assert took < 6.0


# ------------------------------------------------------------------ kịch bản nào dùng lớp nào
def test_only_s1_declares_the_satellite_layer_and_the_real_rain():
    base = get_settings().model_copy(update={"llm_provider": "none"})
    s1 = settings_for(base, load_scenario(DATA, S1))
    assert s1.flood_layer_file == REAL
    assert s1.rainfall_file == DATA / "reference" / "rainfall_s1.json"
    for name in (S3, S5):
        s = settings_for(base, load_scenario(DATA, name))
        assert s.flood_layer_file != REAL
        assert s.rainfall_file is None
        layer = FloodLayer.load(s.flood_layer_file or s.reference_file("flood_zones.geojson"))
        assert layer.zones  # lớp tổng hợp vẫn chạy cho các kịch bản này
        assert all(z.illustrative for z in layer.zones)


def test_a_layer_set_by_hand_wins_over_the_scenario(tmp_path):
    mine = _small(tmp_path).path
    base = get_settings().model_copy()
    explicit = type(base)(flood_layer_file=mine, data_dir=DATA)
    assert settings_for(explicit, load_scenario(DATA, S1)).flood_layer_file == mine


def test_roads_are_closed_by_the_same_layer_that_is_shown_as_evidence(settings, tmp_path):
    path = _small(tmp_path).path
    center = CommandCenter(
        settings.model_copy(update={"flood_layer_file": path}), use_configured_client=False
    )
    assert [p.source for p in center.closures.polygons] == [SATELLITE]
    assert center.closures.polygons[0].captured_at == TAKEN


def test_households_outside_the_image_are_unknown_not_dry(settings, tmp_path):
    center = CommandCenter(
        settings.model_copy(update={"flood_layer_file": _small(tmp_path).path}), use_configured_client=False
    )
    svc = load(
        center,
        hh("H-UOT", at=WET),
        hh("H-KHO", at=FAR),
        hh("H-NGOAI", at=NO_IMAGE),
        hh("H-NGOAI-2", at=NO_IMAGE),
    )
    cov = svc.coverage()
    assert (cov.in_flood, cov.outside_image) == (1, 2)
    assert "2 hộ ở ngoài ảnh vệ tinh, chưa biết có ngập hay không" in cov.label_vi


def test_households_outside_the_image_wait_at_the_end_of_the_review_queue(settings, tmp_path):
    """Thiếu bằng chứng không phải là an toàn (F38 FR-002): hộ ngoài ảnh vẫn phải có người hỏi, sau hộ đang ở trong nước."""
    center = CommandCenter(
        settings.model_copy(update={"flood_layer_file": _small(tmp_path).path}), use_configured_client=False
    )
    svc = load(
        center,
        hh("H-NGOAI", at=NO_IMAGE, cannot_self_move=True),
        hh("H-KHO", at=FAR, cannot_self_move=True),
        hh("H-UOT", at=WET),
    )
    rows = svc.review_queue()
    assert [(r.household_id, r.basis) for r in rows] == [("H-UOT", "vung_ngap"), ("H-NGOAI", "ngoai_anh")]
    assert rows[1].reason_vi.startswith(
        "Ngoài ảnh vệ tinh, chưa biết có ngập · Người không tự di chuyển được"
    )
    svc.record_status("H-NGOAI", HouseholdState.DA_SO_TAN, StatusSource.CAN_BO, "truc-a", center.now())
    assert [r.household_id for r in svc.review_queue()] == ["H-UOT"]
    assert svc.coverage().in_flood == 1  # mẫu số độ phủ vẫn chỉ là hộ trong vùng nước


def test_households_outside_the_image_stay_on_the_map(settings, tmp_path):
    """Hộ mất liên lạc có người không tự đi được mà nằm ngoài ảnh thì bản đồ vẫn phải hiện, kèm dấu chưa biết có ngập."""
    center = CommandCenter(
        settings.model_copy(update={"flood_layer_file": _small(tmp_path).path}), use_configured_client=False
    )
    svc = load(center, hh("H-NGOAI", at=NO_IMAGE), hh("H-KHO", at=FAR), hh("H-UOT", at=WET))
    shown = svc.map_view(Actor(ActorKind.HUMAN, "truc-a", Role.TRUC_XA))["features"]
    assert {f["properties"]["household_id"]: f["properties"]["outside_image"] for f in shown} == {
        "H-NGOAI": True,
        "H-UOT": False,
    }


def test_a_layer_without_a_known_footprint_adds_nobody(settings):
    """Lớp minh họa không khai vùng phủ thì không nói được ai ở ngoài ảnh."""
    center = CommandCenter(settings, use_configured_client=False)
    svc = load(center, hh("H-XA", at=NO_IMAGE))
    assert not center.flood.coverage
    assert svc.review_queue() == []


# ------------------------------------------------------------------ S1 phát lại, chỉ bộ quy tắc
def _replay(*, real_layer: bool) -> dict:
    scenario = load_scenario(DATA, S1)
    base = get_settings().model_copy(update={"llm_provider": "none", "persist_ledger": False})
    s = settings_for(base, scenario) if real_layer else base
    center = CommandCenter(s, use_configured_client=False)
    ReplayRunner(center).run_sync(scenario)
    source = {m.msg_id: m.source_ref for m in center.store.messages.values()}
    by_first: dict[str, dict] = {}
    for inc in center.store.incidents.values():
        members = sorted(source[m] for m, i in center.store.msg_to_incident.items() if i == inc.incident_id)
        gold = [scenario.labels[m] for m in members if m in scenario.labels]
        by_first[members[0]] = {
            "inc": inc,
            "level": inc.triage.category.value if inc.triage else None,
            "gold": min((g["urgency"] for g in gold if g.get("urgency")), default=None),
        }
    return {"center": center, "rows": by_first, "report": evaluate(center, scenario)}


@pytest.fixture(scope="module")
def synthetic_run() -> dict:
    return _replay(real_layer=False)


@pytest.fixture(scope="module")
def real_run() -> dict:
    return _replay(real_layer=True)


def test_s1_loses_no_p1_with_the_real_layer(real_run):
    assert real_run["report"]["p1_missed"] == []
    assert real_run["report"]["incident_p1_missed"] == []
    assert real_run["report"]["true_downgraded_as_suspect"]["count"] == 0


def test_s1_levels_move_only_where_the_synthetic_layer_had_raised_them(synthetic_run, real_run):
    """Đổi từ lớp tổng hợp sang ảnh thật: chỉ một sự vụ đổi mức, và không sự vụ nào xuống dưới nhãn.

    S1-0024 (bà cụ La Hai, hàng xóm đã cõng sang nhà lầu; nhãn P2) nằm ngoài ảnh. Lớp tổng hợp vẽ tay phủ chỗ đó nên trước
    đây lên P1; nay hệ thống không có căn cứ ngập và chuyển người trực xem vì có tin nói đã an toàn."""
    before, after = synthetic_run["rows"], real_run["rows"]
    assert before.keys() == after.keys()
    moved = {
        k: (before[k]["level"], after[k]["level"]) for k in before if before[k]["level"] != after[k]["level"]
    }
    assert moved == {"S1-0024": ("P1", "CHO_NGUOI_DUYET")}
    assert not any(_lower_than_gold(after[k]["gold"], after[k]["level"]) for k in moved)


def test_s1_says_no_image_where_there_is_none(real_run):
    center, notes = real_run["center"], []
    for inc in center.store.incidents.values():
        if inc.location.lat is None:
            continue
        detail = center.incident_detail(inc.incident_id)
        has_zone = any(e["type"] == "vung_ngap" for e in detail["evidence"])
        covered = center.flood.covers(inc.location.lat, inc.location.lon)
        assert (detail["flood_note"] is None) is has_zone
        assert not (has_zone and not covered)
        assert not any("không ngập" in e["detail"] for e in detail["evidence"])
        notes += [detail["flood_note"]] if not covered else []
    assert len(notes) == 8
    assert all(n.startswith("Không có ảnh vệ tinh") for n in notes)


def test_s1_counts_rain_by_commune_and_no_flood_from_commune_centres(real_run):
    counted = {"mua": set(), "vung_ngap": set()}
    for inc in real_run["center"].store.incidents.values():
        for e in inc.evidence:
            if e.active and e.weight > 0 and e.type.value in counted:
                counted[e.type.value].add(inc.location.commune_code)
            if e.type.value == "mua":
                assert "https://open-meteo.com/" in e.detail
                assert not e.illustrative
    # Mưa mô hình chỉ vượt 50 mm trong 6 giờ ở Hòa Thịnh và Hòa Mỹ; không vị trí S1 nào chính xác tới 100 m
    assert counted == {"mua": {"22276", "22285"}, "vung_ngap": set()}
