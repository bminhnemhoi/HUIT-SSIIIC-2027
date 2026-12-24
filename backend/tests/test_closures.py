"""F23 T007 (GĐ1): lớp chặn đường mà tuyến đường bộ phải tránh (data-model.md của F23, mục 1–2).

- Mã nội dung (``content_hash``) đổi khi sửa một đỉnh, không đổi khi chỉ đổi thứ tự đa giác; không nhận mã từ ngoài.
- Đa giác hỏng bị từ chối với lời tiếng Việt: vòng không khép, tự cắt, đảo kinh vĩ, ngoài địa bàn, vùng người vẽ thiếu
  người vẽ hay lý do. Thêm một đa giác hỏng thì lớp giữ nguyên phiên bản cũ.
- Đoạn thẳng cắt đa giác, nằm trong đa giác, hay chạm mép trong dung sai đều tính là giao; đoạn nằm trong lỗ thì không.
- Điểm tiếp cận: mép đa giác chứa điểm đến, lùi ra ngoài về phía điểm đi.

Đa giác là dữ liệu tổng hợp gần tâm xã Hòa Thịnh (S1); tọa độ ``(kinh độ, vĩ độ)`` như GeoJSON.
"""

from __future__ import annotations

import json
import random
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path

import pytest

from cuunan.domain.models import ClosureLayer, ClosurePolygon
from cuunan.domain.planar import point_in_ring, project, segment_distance
from cuunan.geo.area import OperatingArea
from cuunan.geo.closures import (
    access_point,
    add_closure,
    containing,
    crosses,
    layer_from_flood_geojson,
    snapshot,
)
from cuunan.geo.coords import haversine_m

AT = datetime(2025, 11, 19, 21, 0, tzinfo=UTC)
# Khung địa bàn tổng hợp quanh Phú Yên cũ (vĩ độ nhỏ, kinh độ nhỏ, vĩ độ lớn, kinh độ lớn)
AREA = OperatingArea(boxes=((12.6, 108.6, 13.8, 109.5),))
# Hình vuông khoảng 2,2 km x 2,2 km
SQUARE = [(109.24, 12.88), (109.26, 12.88), (109.26, 12.90), (109.24, 12.90), (109.24, 12.88)]
HOLE = [(109.248, 12.888), (109.252, 12.888), (109.252, 12.892), (109.248, 12.892), (109.248, 12.888)]


def _poly(cid="Z-1", rings=None, **kw) -> ClosurePolygon:
    return ClosurePolygon(
        closure_id=cid,
        kind=kw.pop("kind", "vung_ngap"),
        rings=rings or [SQUARE],
        source=kw.pop("source", "synthetic"),
        **kw,
    )


def _layer(*polys) -> ClosureLayer:
    return ClosureLayer.build("lop-chan-test", list(polys), flood_source_version="test", created_at=AT)


def test_content_hash_changes_on_vertex_edit():
    base = _layer(_poly("Z-1"), _poly("Z-2", rings=[[(x + 0.05, y) for x, y in SQUARE]]))
    moved = list(SQUARE)
    moved[2] = (109.2601, 12.90)
    edited = _layer(_poly("Z-1", rings=[[*moved[:-1], moved[0]]]), base.polygons[1])
    assert edited.content_hash != base.content_hash
    # Thứ tự đưa vào không quan trọng: lớp sắp theo closure_id.
    swapped = _layer(base.polygons[1], base.polygons[0])
    assert swapped.content_hash == base.content_hash
    assert [p.closure_id for p in swapped.polygons] == ["Z-1", "Z-2"]
    # Làm tròn 6 chữ số: lệch ở chữ số thứ 9 không đổi mã.
    tiny = _layer(_poly("Z-1", rings=[[(x + 1e-9, y) for x, y in SQUARE]]), base.polygons[1])
    assert tiny.content_hash == base.content_hash
    assert snapshot(base) == f"lop-chan-test@{base.content_hash[:12]}"
    assert snapshot(_layer()) == "chưa áp dụng vùng ngập: lớp chặn rỗng"
    with pytest.raises(ValueError, match="content_hash"):
        ClosureLayer.model_validate({**base.model_dump(), "content_hash": "0" * 64})


@pytest.mark.parametrize(
    ("rings", "kw", "message"),
    [
        ([SQUARE[:-1]], {}, "khép kín"),
        (
            [[(109.24, 12.88), (109.26, 12.90), (109.26, 12.88), (109.24, 12.90), (109.24, 12.88)]],
            {},
            "tự cắt",
        ),
        ([[(y, x) for x, y in SQUARE]], {}, "đảo"),
        ([[(x, y) for x, y in SQUARE[:2]] + [SQUARE[0]]], {}, "4 điểm"),
        ([SQUARE], {"kind": "nguoi_ve", "drawn_by": "truc-xa-b"}, "lý do"),
        ([SQUARE], {"kind": "nguoi_ve", "reason": "cầu sập"}, "người vẽ"),
    ],
    ids=["khong-khep", "tu-cat", "dao-kinh-vi", "it-dinh", "thieu-ly-do", "thieu-nguoi-ve"],
)
def test_invalid_polygon_rejected(rings, kw, message):
    with pytest.raises(ValueError, match=message):
        _poly(rings=rings, **kw)


def test_out_of_area_polygon_rejected_and_layer_keeps_old_version():
    layer = _layer(_poly("Z-1"))
    nha_trang = [(109.18, 12.24), (109.20, 12.24), (109.20, 12.26), (109.18, 12.26), (109.18, 12.24)]
    drawn = ClosurePolygon(
        closure_id="cl-0000000001",
        kind="nguoi_ve",
        rings=[nha_trang],
        source="nguoi_ve",
        drawn_by="truc-xa-b",
        reason="đường sạt",
        captured_at=AT,
    )
    with pytest.raises(ValueError, match="ngoài địa bàn"):
        add_closure(layer, drawn, AREA, created_at=AT)
    assert layer.content_hash == _layer(_poly("Z-1")).content_hash  # bất biến: lớp cũ không bị sửa
    with pytest.raises(ValueError, match="đã có"):
        add_closure(layer, _poly("Z-1"), AREA, created_at=AT)
    ok = add_closure(
        layer, drawn.model_copy(update={"rings": [[(x + 0.05, y) for x, y in SQUARE]]}), AREA, created_at=AT
    )
    assert len(ok.polygons) == 2
    assert ok.content_hash != layer.content_hash


def test_segment_crossing_detected_with_edge_tolerance():
    layer = _layer(_poly("Z-1", rings=[SQUARE, HOLE]))
    west, east = (12.89, 109.23), (12.89, 109.27)  # (vĩ độ, kinh độ)
    assert crosses(layer, [west, east])  # xuyên qua
    assert crosses(layer, [(12.885, 109.245), (12.886, 109.246)])  # nằm hẳn trong
    assert not crosses(layer, [(12.87, 109.23), (12.87, 109.27)])  # đi ngoài, cách mép khoảng 1,1 km
    # Đi song song mép nam, cách mép khoảng 3 m: trong dung sai 5 m là giao; dung sai 1 m thì không.
    skim = [(12.88 - 0.000027, 109.23), (12.88 - 0.000027, 109.27)]
    assert crosses(layer, skim)
    assert not crosses(layer, skim, tol_m=1.0)
    assert crosses(
        layer, [(12.875, 109.25), (12.885, 109.25), (12.875, 109.25)]
    )  # đường gấp khúc đi vào rồi ra
    # Trong lỗ (đảo khô giữa vùng ngập), cách mép lỗ hơn dung sai: không giao.
    assert not crosses(layer, [(12.8895, 109.2495), (12.8905, 109.2505)])
    assert not crosses(_layer(), [west, east])


def test_quick_check_agrees_with_checking_every_edge():
    """Phép kiểm bỏ qua đoạn ở xa vùng (cho tuyến vài trăm điểm) phải ra đúng kết quả của phép kiểm hết mọi cạnh."""
    ref = Path(__file__).resolve().parents[2] / "data" / "reference" / "flood_zones.geojson"
    layer = layer_from_flood_geojson(json.loads(ref.read_text(encoding="utf-8")), "lop", created_at=AT)

    def every_edge(line):
        for poly in layer.polygons:
            lat0 = poly.rings[0][0][1]
            ring = [project(lat, lon, lat0) for lon, lat in poly.rings[0]]
            pts = [project(lat, lon, lat0) for lat, lon in line]
            if any(point_in_ring(p, ring) for p in pts):
                return True
            segs = list(pairwise(pts)) or [(pts[0], pts[0])]
            if any(segment_distance(a, b, c, d) <= 5.0 for a, b in segs for c, d in pairwise(ring)):
                return True
        return False

    rng = random.Random(23)
    corners = [corner for poly in layer.polygons for corner in poly.rings[0]]
    seen = set()
    for k in range(400):  # điểm rải quanh đỉnh vùng: sát mép (vài mét), vừa, và xa
        lon, lat = corners[int(rng.random() * len(corners))]
        spread = (5e-5, 1e-3, 2e-2)[k % 3]
        line = [
            (lat + (rng.random() - 0.5) * spread, lon + (rng.random() - 0.5) * spread)
            for _ in range(1 + k % 4)
        ]
        seen.add(every_edge(line))
        assert crosses(layer, line) == every_edge(line), line
    assert seen == {True, False}


def test_containing_and_access_point():
    layer = _layer(_poly("Z-1", rings=[SQUARE, HOLE]))
    assert containing(layer, 12.885, 109.245).closure_id == "Z-1"
    assert containing(layer, 12.89, 109.25) is None  # trong lỗ
    assert containing(layer, 12.87, 109.25) is None
    origin, dest = (12.89, 109.20), (12.885, 109.245)  # đi từ phía tây vào
    p = access_point(layer, origin, dest)
    assert p is not None
    assert containing(layer, *p) is None  # đã lùi ra ngoài
    assert p[1] < 109.24  # phía tây mép
    assert 25.0 <= haversine_m(p[0], p[1], p[0], 109.24) <= 35.0  # lùi khoảng 30 m
    assert access_point(layer, origin, (12.87, 109.25)) is None  # điểm đến không ở trong vùng chặn


def test_s1_flood_zones_load_as_a_valid_layer():
    ref = Path(__file__).resolve().parents[2] / "data" / "reference" / "flood_zones.geojson"
    layer = layer_from_flood_geojson(
        json.loads(ref.read_text(encoding="utf-8")), "lop-chan-S1", created_at=AT
    )
    assert len(layer.polygons) == 10
    assert {p.kind for p in layer.polygons} == {"vung_ngap"}
    assert all(p.depth_class for p in layer.polygons)
    assert snapshot(layer).startswith("lop-chan-S1@")
