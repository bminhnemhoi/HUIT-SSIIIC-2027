"""Công cụ ``data/tools/build_national_house_counts.py``: đếm công trình theo ô 200 m trên một mảnh tự dựng, không cần dữ liệu tải về."""

import gzip
import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

from cuunan.geo.grid import DLAT, DLON, cell_center, cell_of

_PATH = Path(__file__).resolve().parents[2] / "data" / "tools" / "build_national_house_counts.py"
HERE = (13.0, 108.0)


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("build_national_house_counts", _PATH)
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = _load()
KEY = tool.quadkey(*HERE)


def _house(lat: float, lon: float, size: float = 0.0001) -> str:
    """Mái nhà vuông, đỉnh đầu ở (lat, lon), kéo về phía bắc và đông."""
    ring = [[lon, lat], [lon + size, lat], [lon + size, lat + size], [lon, lat + size], [lon, lat]]
    return json.dumps(
        {"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": [ring]}}
    )


def _tile(folder: Path, name: str, lines: list[str]) -> Path:
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return path


def _cell(di: int = 0, dj: int = 0) -> tuple[int, int]:
    i, j = cell_of(*HERE)
    return i + di, j + dj


def test_quadkey_matches_the_published_example() -> None:
    # Ví dụ của tài liệu Bing Maps Tile System: ô (3, 5) ở bậc 3 có mã 213
    lon = (3 + 0.5) / 8 * 360 - 180
    assert tool.quadkey(-55.0, lon, 3) == "213"


def test_counts_are_sorted_and_repeatable(tmp_path: Path) -> None:
    here, east = cell_center(_cell()), cell_center(_cell(0, 1))
    south = cell_center(_cell(-1, 5))
    _tile(tmp_path / "in", f"{KEY}_.csv.gz", [_house(*p) for p in (east, here, south, here)])
    assert tool.main([str(tmp_path / "in"), str(tmp_path / "a")]) == 0
    assert tool.main([str(tmp_path / "in"), str(tmp_path / "b")]) == 0
    out = (tmp_path / "a" / f"{KEY}.csv").read_bytes()
    rows = [(*_cell(-1, 5), 1), (*_cell(), 2), (*_cell(0, 1), 1)]
    assert out == b"".join(b"%d,%d,%d\r\n" % r for r in rows)
    assert out == (tmp_path / "b" / f"{KEY}.csv").read_bytes()
    assert [p.name for p in (tmp_path / "a").iterdir()] == [f"{KEY}.csv"]


def test_house_across_an_edge_follows_the_chosen_point(tmp_path: Path) -> None:
    i, j = _cell()
    # đỉnh đầu ngay dưới mép bắc của ô, phần lớn mái ở ô phía bắc
    _tile(tmp_path / "in", f"{KEY}_.csv.gz", [_house((i + 1) * DLAT - 1e-5, (j + 0.5) * DLON)])
    # không nêu gì thì là đỉnh đầu: bộ tệp đã dùng cho F08 R-12 được đếm như vậy
    for name, chosen, row in (("a", [], i), ("b", ["--point", "trung-binh"], i + 1)):
        assert tool.main([str(tmp_path / "in"), str(tmp_path / name), *chosen]) == 0
        assert (tmp_path / name / f"{KEY}.csv").read_text().strip() == f"{row},{j},1"


def test_parts_of_one_tile_in_source_folders_are_added(tmp_path: Path) -> None:
    line = _house(*cell_center(_cell()))
    for part in ("part-00001.csv.gz", "part-00002.csv.gz"):
        _tile(tmp_path / "in" / f"quadkey={KEY}", part, [line])
    assert tool.main([str(tmp_path / "in"), str(tmp_path / "out")]) == 0
    assert (tmp_path / "out" / f"{KEY}.csv").read_text().strip().endswith(",2")


def test_wrong_name_broken_line_or_cut_file_writes_nothing(tmp_path: Path) -> None:
    good = _house(*cell_center(_cell()))
    _tile(tmp_path / "ten", "132210103_.csv.gz", [good])
    _tile(tmp_path / "dong", f"{KEY}_.csv.gz", [good, '{"geometry": null}'])
    cut = _tile(tmp_path / "cut", f"{KEY}_.csv.gz", [good] * 500)
    cut.write_bytes(cut.read_bytes()[:-20])
    for folder, error in (("ten", ValueError), ("dong", ValueError), ("cut", EOFError)):
        with pytest.raises(error):
            tool.main([str(tmp_path / folder), str(tmp_path / "out")])
    assert not list((tmp_path / "out").glob("*"))


def test_a_few_houses_just_past_the_edge_are_kept_but_many_are_refused(tmp_path: Path) -> None:
    west = int((HERE[1] + 180) / 360 * 2**tool.LEVEL) / 2**tool.LEVEL * 360 - 180
    inside, past = _house(*cell_center(_cell())), _house(HERE[0], west - 0.001)
    _tile(tmp_path / "it", f"{KEY}_.csv.gz", [inside] * 97 + [past] * 3)
    _tile(tmp_path / "nhieu", f"{KEY}_.csv.gz", [inside] * 90 + [past] * 10)
    assert tool.main([str(tmp_path / "it"), str(tmp_path / "out")]) == 0
    with pytest.raises(ValueError, match="90/100"):
        tool.main([str(tmp_path / "nhieu"), str(tmp_path / "out2")])


def test_file_that_reads_back_differently_is_not_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _tile(tmp_path / "in", f"{KEY}_.csv.gz", [_house(*HERE)])
    monkeypatch.setattr(tool.csv, "reader", lambda _: [("1", "2", "3")])
    with pytest.raises(OSError, match="đọc lại khác"):
        tool.main([str(tmp_path / "in"), str(tmp_path / "out")])
    assert not list((tmp_path / "out").glob("*.csv"))


def test_file_without_a_tile_code_is_refused(tmp_path: Path) -> None:
    _tile(tmp_path / "in", "part-00001.csv.gz", [_house(*HERE)])
    with pytest.raises(ValueError, match="mã mảnh"):
        tool.main([str(tmp_path / "in"), str(tmp_path / "out")])
