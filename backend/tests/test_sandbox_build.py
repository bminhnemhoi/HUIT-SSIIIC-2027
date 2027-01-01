"""Bộ dựng dữ liệu sa bàn (F40 T005, T006, T061; AC-F40-28, AC-F40-29).

Đầu vào là một thung lũng 64 × 64 ô dựng ngay trong kiểm thử, ghi ra GeoTIFF rồi chạy cả chuỗi như dữ liệu thật."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, TiffImagePlugin

TOOLS = Path(__file__).resolve().parents[2] / "data" / "tools" / "sandbox"
sys.path.insert(0, str(TOOLS))
import build  # noqa: E402
import fetch  # noqa: E402
import tiles  # noqa: E402

CELL = 1 / 3600
WEST, NORTH = 109.2, 13.0
STREAM_COL = 32


def valley() -> np.ndarray:
    """Sông chảy từ Bắc xuống Nam ở cột 32 (dốc 5 cm mỗi ô), hai sườn cao dần 1 m mỗi ô."""
    rows, cols = np.mgrid[0:64, 0:64]
    return (20 - rows * 0.05 + np.abs(cols - STREAM_COL)).astype(np.float32)


def sources_file(tmp_path: Path, dem: np.ndarray, **change: str) -> Path:
    raw = tmp_path / "raw"
    raw.mkdir(exist_ok=True)
    tags = TiffImagePlugin.ImageFileDirectory_v2()
    tags[33550], tags.tagtype[33550] = (CELL, CELL, 0.0), 12
    tags[33922], tags.tagtype[33922] = (0.0, 0.0, 0.0, WEST, NORTH, 0.0), 12
    Image.fromarray(dem).save(raw / "O.tif", tiffinfo=tags)
    values = {"licence": "copernicus-dem-glo30", "attribution": "Nguồn: thử", "tile_format": "png"} | change
    digest = values.get("digest") or hashlib.sha256((raw / "O.tif").read_bytes()).hexdigest()
    path = tmp_path / "sources.toml"
    path.write_text(
        f"""allowed_licences = ["copernicus-dem-glo30", "public-domain"]
[sources.thu]
name = "Thung lũng thử"
release = "1"
licence = "{values["licence"]}"
attribution = "{values["attribution"]}"
resolution_m = 30
vertical_error_cm = 150
[sources.thu.tiles]
O = "{digest}"
[build]
source = "thu"
bbox = [{WEST}, {NORTH - 64 * CELL}, {WEST + 64 * CELL}, {NORTH}]
buffer_km = 0.1
stream_threshold_km2 = 0.5
minzoom = 11
maxzoom = 12
tile_format = "{values["tile_format"]}"
""",
        encoding="utf-8",
    )
    return path


def run(tmp_path: Path, sources: Path, name: str) -> dict[str, bytes]:
    out = tmp_path / name
    build.run(sources, tmp_path / "raw", out / "build", out / "web", out / "CHECKSUMS.txt")
    return {str(p.relative_to(out)): p.read_bytes() for p in sorted(out.rglob("*")) if p.is_file()}


@pytest.mark.parametrize(
    "change", [{"licence": "cc-by-nc-sa-4.0"}, {"attribution": " "}, {"tile_format": "jpg"}, {"digest": "00"}]
)
def test_build_refuses_unlisted_licence(tmp_path, change):
    """Giấy phép lạ, thiếu câu ghi nguồn, định dạng mất dữ liệu, ô nguồn lạ: dừng và chưa ghi tệp nào."""
    with pytest.raises(SystemExit):
        run(tmp_path, sources_file(tmp_path, valley(), **change), "ra")
    assert not (tmp_path / "ra").exists()


def test_build_is_reproducible(tmp_path):
    sources = sources_file(tmp_path, valley())
    first, second = run(tmp_path, sources, "a"), run(tmp_path, sources, "b")
    stamped = {k for k in first if k.endswith("manifest.json")}  # chỉ manifest mang giờ dựng
    assert {k: v for k, v in first.items() if k not in stamped} == {
        k: v for k, v in second.items() if k not in stamped
    }
    listed = dict(reversed(line.split()) for line in first["CHECKSUMS.txt"].decode().splitlines())
    for key, data in first.items():
        name = Path(key).name
        if name != "CHECKSUMS.txt" and key not in stamped:
            assert listed.pop(name) == hashlib.sha256(data).hexdigest()
    assert listed == {}


def test_hand_zero_on_stream(tmp_path):
    hand = build.run(
        sources_file(tmp_path, valley()), tmp_path / "raw", tmp_path / "b", tmp_path / "w", tmp_path / "c"
    )
    middle = hand[40, :]
    assert middle[STREAM_COL] == 0
    right = middle[STREAM_COL:60].astype(int)
    assert (np.diff(right) > 0).all()  # cao dần lên sườn
    assert right[10] == pytest.approx(1000, abs=60)  # mười ô về phía đông cao hơn lòng sông tại chỗ 10 m


def test_closed_basin_drains_and_barrier_is_cut():
    """Vùng trũng kín vẫn có đường ra; "đập" lẫn trong mô hình bề mặt không làm đoạn sông phía trên thành cao."""
    dem = valley()
    dem[30, :] += 6  # một dải cao 6 m chắn ngang thung lũng, như tán cây hoặc mặt cầu
    area = np.full(64, 900.0)
    hand = build.hand_cm(dem, area, 0.5)
    assert hand[29, STREAM_COL] == 0
    assert hand[40, STREAM_COL] == 0
    # Ngay sau dải chắn: so với lòng sông đã đào xuyên, không phải so với đỉnh dải chắn
    assert hand[29, STREAM_COL + 5] == pytest.approx(500, abs=60)


def test_lake_surface_is_water_not_high_ground():
    """Mặt hồ (chín ô kề nhau cùng độ cao) là nước, HAND bằng 0; bờ hồ so với mặt hồ, không so với sông dưới đập."""
    dem = valley()
    dem[20:30, 45:55] = 40.0
    hand = build.hand_cm(dem, np.full(64, 900.0), 0.5)
    assert (hand[20:30, 45:55] == 0).all()
    assert build.still_water(dem).sum() == 100  # sườn dốc không bị nhận nhầm là mặt nước


def test_sea_and_missing_cells_never_flood():
    dem = valley()
    dem[60:, :] = 0.0
    dem[10, 10] = np.nan
    hand = build.hand_cm(dem, np.full(64, 900.0), 0.5)
    assert (hand[60:, :] == build.NODATA).all()
    assert hand[10, 10] == build.NODATA
    rgb = tiles.terrarium(np.array([[tiles.DRY_M, 1.23]]))
    metres = rgb[..., 0] * 256.0 + rgb[..., 1] + rgb[..., 2] / 256 - 32768
    assert metres[0].tolist() == [9000.0, pytest.approx(1.23, abs=1 / 256)]


def test_pmtiles_ids_follow_the_spec():
    """Bốn giá trị mẫu của đặc tả PMTiles v3 (mục Tile ID)."""
    assert [tiles.tile_id(t) for t in ((0, 0, 0), (1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0), (2, 0, 0))] == [
        0,
        1,
        2,
        3,
        4,
        5,
    ]
    assert tiles.tile_id((12, 3423, 1763)) == 19078479


def package(tmp_path: Path) -> Path:
    """Gói đã dựng, năm tệp trong một thư mục như tệp đính kèm của bản phát hành."""
    out = tmp_path / "goi"
    run(tmp_path, sources_file(tmp_path, valley()), "goi")
    flat = tmp_path / "phang"
    flat.mkdir()
    for p in [*(out / "web").glob("*.pmtiles"), *(out / "build").glob("*")]:
        (flat / p.name).write_bytes(p.read_bytes())
    return flat


def test_fetch_installs_the_verified_package(tmp_path):
    flat = package(tmp_path)
    names = fetch.install(str(flat), tmp_path / "goi" / "CHECKSUMS.txt", tmp_path / "sv", tmp_path / "web")
    assert names == ["hand.pmtiles", "hand_cm.npy", "hand_transform.json", "terrain.pmtiles"]
    assert (tmp_path / "web" / "manifest.json").read_bytes() == (
        tmp_path / "goi" / "web" / "manifest.json"
    ).read_bytes()
    assert (
        json.loads((tmp_path / "sv" / "manifest.json").read_text("utf-8"))["source_name"] == "Thung lũng thử"
    )


def test_fetch_rejects_tampered_file(tmp_path):
    flat = package(tmp_path)
    data = bytearray((flat / "hand.pmtiles").read_bytes())
    data[-1] ^= 1
    (flat / "hand.pmtiles").write_bytes(data)
    with pytest.raises(SystemExit, match=r"hand\.pmtiles"):
        fetch.install(str(flat), tmp_path / "goi" / "CHECKSUMS.txt", tmp_path / "sv", tmp_path / "web")
    assert not (tmp_path / "sv").exists()
    assert not (tmp_path / "web").exists()
