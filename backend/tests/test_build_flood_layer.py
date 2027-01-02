"""Công cụ ``data/tools/build_flood_layer.py`` (F10 T030), chạy trên một gói nhỏ tự dựng theo dạng của Copernicus.

Không cần gói thật: gói đó nặng và chỉ Vai A tải về. Tệp ``data/reference/flood_zones_emsr848.geojson`` đã sinh từ gói thật
thì kiểm ở ``test_observed_flood_layer.py``.
"""

from __future__ import annotations

import importlib.util
import json
import math
import struct
import zipfile
from pathlib import Path
from types import ModuleType

import pytest
import shapely
from shapely.geometry import Polygon, shape

from cuunan.geo import FloodLayer

REPO = Path(__file__).resolve().parents[2]


def _tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "build_flood_layer", REPO / "data" / "tools" / "build_flood_layer.py"
    )
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = _tool()

FRAME = (109.0, 13.0, 109.2, 13.2)
AREA = [
    [109.05, 13.05],
    [109.35, 13.05],
    [109.35, 13.15],
    [109.05, 13.15],
    [109.05, 13.05],
]  # tràn khung về phía đông
STEP = 0.0001


def _wavy(west: float, south: float, size: float) -> list[list[float]]:
    """Hình vuông có bờ răng cưa cỡ điểm ảnh (khoảng 11 m), như bờ nước cắt từ ảnh radar."""
    n = round(size / (2 * STEP))
    top = [
        [west + 2 * k * STEP + d * STEP, south + size + (STEP if d else 0)] for k in range(n) for d in (0, 1)
    ]
    return [[west, south], *top, [west + size, south + size], [west + size, south], [west, south]]


def _square(west: float, south: float, size: float) -> list[list[float]]:
    e, n = west + size, south + size
    return [[west, south], [west, n], [e, n], [e, south], [west, south]]


BIG = [_wavy(109.10, 13.08, 0.02), _square(109.105, 13.085, 0.004), _square(109.115, 13.095, 0.0002)]
ACROSS = [_square(109.19, 13.10, 0.02)]  # một nửa nằm ngoài khung
OUTSIDE = [_square(109.30, 13.10, 0.01)]


def _dbf(rows: list[dict[str, str]]) -> bytes:
    names = list(rows[0])
    size, header = 1 + 40 * len(names), 32 + 32 * len(names) + 1
    head = struct.pack("<BBBBIHH20x", 3, 125, 11, 21, len(rows), header, size)
    fields = b"".join(
        n.encode().ljust(11, b"\0") + b"C" + b"\0" * 4 + bytes([40]) + b"\0" * 15 for n in names
    )
    body = b"".join(b" " + b"".join(r[n].encode().ljust(40) for n in names) for r in rows)
    return head + fields + b"\r" + body + b"\x1a"


def _zip(
    path: Path,
    *,
    kind: str = "DEL_PRODUCT",
    sensor: str = "Sentinel-1",
    clock: str = "T22:36:00Z",
    phase: str = "Post-event",
    method: str = "Semi-automatic extraction",
    zones: list | None = None,
) -> Path:
    stem = f"EMSR848_AOI17_{kind}_"

    def features(polygons: list, **props: object) -> str:
        return json.dumps(
            {
                "features": [
                    {
                        "type": "Feature",
                        "properties": props,
                        "geometry": {"type": "Polygon", "coordinates": p},
                    }
                    for p in polygons
                ]
            }
        )

    sources = [
        {
            "src_id": "1",
            "source_nam": "Other",
            "src_date": "01/01/2020",
            "source_tm": "T00:00:00Z",
            "eventphase": "Pre-event",
        },
        {
            "src_id": "2",
            "source_nam": sensor,
            "src_date": "20/11/2025",
            "source_tm": clock,
            "eventphase": phase,
        },
    ]
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(
            f"{stem}observedEventA_v1.json",
            features([OUTSIDE, BIG, ACROSS] if zones is None else zones, dmg_src_id=2, det_method=method),
        )
        zf.writestr(f"{stem}areaOfInterestA_v1.json", features([[AREA]]))
        zf.writestr(f"{stem}source_v1.dbf", _dbf(sources))
    return path


@pytest.fixture
def layer(tmp_path: Path) -> dict:
    return tool.build(_zip(tmp_path / "goi.zip"), frame=FRAME)


def test_zones_and_coverage_are_cut_to_the_frame(layer):
    shapes = [shape(f["geometry"]) for f in layer["features"]]
    assert len(shapes) == 2  # vùng nằm hẳn ngoài khung không vào lớp
    frame = shapely.box(*FRAME)
    assert all(frame.covers(s) for s in shapes)
    # vùng phủ là phần ảnh THẬT SỰ có trong khung, không phải cả khung: ngoài đó phải trả lời "không có ảnh"
    assert shape(layer["coverage"]).bounds == pytest.approx((109.05, 13.05, 109.2, 13.15))


def test_holes_are_kept_and_only_noise_is_dropped(layer):
    big = max((shape(f["geometry"]) for f in layer["features"]), key=lambda s: s.area)
    assert len(big.interiors) == 1  # khoảng khô 400 m còn, lỗ 20 m (dưới đơn vị vẽ của nơi cấp) bỏ
    assert not big.contains(shapely.Point(109.107, 13.087))
    assert big.contains(shapely.Point(109.1151, 13.0951))


def test_simplification_is_small_valid_and_its_error_is_written_down(layer):
    big = max((shape(f["geometry"]) for f in layer["features"]), key=lambda s: s.area)
    assert shapely.get_num_coordinates(big) < 20 < len(BIG[0])  # bờ răng cưa 200 đỉnh
    assert all(shape(f["geometry"]).is_valid for f in layer["features"])
    said = layer["simplify"]
    kx, ky = tool.M_LON * math.cos(math.radians(13.1)), tool.M_LAT
    flat = [shapely.transform(g, lambda c: c * [kx, ky]) for g in (Polygon(BIG[0]).boundary, big.boundary)]
    real = max(shapely.distance(shapely.points(shapely.get_coordinates(flat[0])), flat[1]))
    assert 0 < real <= said["max_shift_m"] + 0.1  # số ghi trong tệp là số đo, không phải số mong muốn
    assert said["max_shift_m"] <= tool.RMSE_M
    assert said["area_disagree_pct"] < 5


def test_the_backend_reads_every_attribute_it_needs(layer, tmp_path):
    out = tmp_path / "lop.geojson"
    tool.write(layer, out)
    loaded = FloodLayer.load(out)
    zone = loaded.zones[0]
    assert not zone.illustrative
    assert zone.captured_at is not None
    assert (
        zone.captured_at.isoformat() == "2025-11-20T22:36:00+00:00"
    )  # giờ UTC trong bảng nguồn, không phải giờ địa phương
    assert zone.provider == "Copernicus EMS EMSR848, Sentinel-1"
    for needed in (
        "Liên minh châu Âu",
        "Copernicus Emergency Management Service",
        "EMSR848",
        "AOI17",
        "đơn giản hóa",
    ):
        assert needed in (zone.attribution or "")
    assert zone.depth_class is None  # sản phẩm này không đo độ sâu: không được gán độ sâu
    assert loaded.covers(13.1, 109.1)
    assert not loaded.covers(13.1, 109.01)


def test_same_input_gives_the_same_bytes(tmp_path):
    raw = _zip(tmp_path / "goi.zip")
    names = [tmp_path / "a.geojson", tmp_path / "b.geojson"]
    for out in names:
        tool.write(tool.build(raw, frame=FRAME), out)
    assert names[0].read_bytes() == names[1].read_bytes()


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"kind": "DEL_MONIT01"}, "thương mại"),
        ({"sensor": "ICEYE"}, "không phải ảnh mở"),
        ({"sensor": "TerraSAR-X"}, "không phải ảnh mở"),
        ({"method": "Modelling"}, "mô hình"),
        ({"clock": "T22:36:00"}, "UTC"),
        ({"phase": "Pre-event"}, "sau khi xảy ra"),
        ({"zones": [OUTSIDE]}, "rỗng"),
    ],
)
def test_a_product_we_may_not_use_is_refused(tmp_path, change, why):
    with pytest.raises(tool.SourceError, match=why):
        tool.build(_zip(tmp_path / "goi.zip", **change), frame=FRAME)


def test_a_refused_product_leaves_no_file(tmp_path, monkeypatch, capsys):
    raw, out = _zip(tmp_path / "goi.zip", sensor="ICEYE"), tmp_path / "lop.geojson"
    monkeypatch.setattr("sys.argv", ["build_flood_layer.py", str(raw), "--out", str(out)])
    assert tool.main() == 1
    assert "Không dựng được lớp ngập" in capsys.readouterr().err
    assert not out.exists()
