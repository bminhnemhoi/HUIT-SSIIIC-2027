"""Kiểm thử đỏ cho script dựng atlas (T066) và tệp atlas đã commit (T067) của F41.

Hợp đồng gọi script (tên hàm do phiếu A4 chọn, T071 phải theo; spec không đặt tên hàm):

- ``build(sources_path: Path, out_dir: Path) -> Path`` đọc ``sources.toml``, ghi ``vn34.json`` và ``SOURCES.md``
  vào ``out_dir``, trả đường dẫn ``vn34.json``.
- ``url`` của mỗi ``[[layer]]`` là http(s) hoặc đường dẫn tương đối so với thư mục chứa ``sources.toml`` (để kiểm
  thử chạy được ngoại tuyến trên dữ liệu tổng hợp).
- GeoJSON đầu vào: mỗi Feature có ``properties.code`` và ``properties.name``; hình Polygon hoặc MultiPolygon.
- ``merge_table``: JSON ``{"<mã mới>": {"name": "...", "from": ["<mã cũ>", ...]}}``.
- ``projection`` trong ``vn34.json`` theo đúng khuôn của data-model.md mục 6.3
  (``"Mercator, khung <lon_min>°–<lon_max>° Đ, <lat_min>°–<lat_max>° B"``) và ``viewBox`` là khung đã chiếu đó,
  không thêm lề, để kiểm thử chiếu được điểm kinh/vĩ độ vào hệ tọa độ của ``path``.
- ``path`` chỉ dùng lệnh M/L/H/V/Z (tuyệt đối hoặc tương đối).

Nguồn 34 mã tỉnh cho ``test_province_risk_file_valid``: ưu tiên ``vn34.json``; khi chưa có thì đọc
``web/public/geo/vn-provinces.geojson`` đã commit trong repo (34 hình tỉnh, hai quần đảo có
``isArchipelago: true``).

Sáu ca T066/T067 mang ``xfail(strict=True)`` để CI xanh tới khi T071 xong, giống ``test.fail`` ở web/e2e: ca vẫn
chạy, và khi T071 làm ca xanh thì strict làm pytest báo lỗi để nhắc gỡ dấu.
"""

from __future__ import annotations

import gzip
import importlib.util
import json
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from shapely.geometry import Point, shape

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "atlas"
ATLAS_SCRIPT = ROOT / "data" / "tools" / "atlas" / "build_atlas.py"
ISLANDS_CHECKLIST = ROOT / "data" / "tools" / "atlas" / "islands_checklist.json"
ATLAS_DIR = ROOT / "web" / "src" / "design" / "atlas"
VN34 = ATLAS_DIR / "vn34.json"
PROVINCE_RISK = ATLAS_DIR / "province-risk.json"
SOURCES_MD = ATLAS_DIR / "SOURCES.md"
VOCAB = ROOT / "web" / "src" / "lib" / "vocab.ts"
COMMITTED_PROVINCE_GEOJSON = ROOT / "web" / "public" / "geo" / "vn-provinces.geojson"
S1_SCENARIO = ROOT / "data" / "scenarios" / "S1-dong-dak-lak-2025-11" / "scenario.json"

MAX_ATLAS_GZIP_BYTES = 400 * 1024
PATH_TOKEN = re.compile(r"[MmLlHhVvZz]|-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")
PROJECTION = re.compile(
    r"Mercator,\s*khung\s*(-?\d+(?:\.\d+)?)°\s*[–-]\s*(-?\d+(?:\.\d+)?)°\s*Đ,"
    r"\s*(-?\d+(?:\.\d+)?)°\s*[–-]\s*(-?\d+(?:\.\d+)?)°\s*B"
)


def _load_build():
    """Nạp ``build`` từ script dựng; tệp chưa có là ca ĐỎ, không phải ca bị bỏ qua."""
    assert ATLAS_SCRIPT.is_file(), "chờ T071: chưa có data/tools/atlas/build_atlas.py"
    spec = importlib.util.spec_from_file_location("build_atlas_under_test", ATLAS_SCRIPT)
    assert spec is not None, f"không nạp được {ATLAS_SCRIPT}"
    assert spec.loader is not None, f"không nạp được {ATLAS_SCRIPT}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    build = getattr(module, "build", None)
    assert callable(build), "data/tools/atlas/build_atlas.py phải có hàm build(sources_path, out_dir) -> Path"
    return build


def _read_json(path: Path) -> dict[str, Any]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(doc, dict), f"{path.name} phải là một đối tượng JSON"
    return doc


def _parse_path(d: str) -> list[list[tuple[float, float]]]:
    """Tách chuỗi đường SVG thành các vòng điểm; đọc được M/L/H/V/Z tuyệt đối và tương đối."""
    tokens = PATH_TOKEN.findall(d)
    rings: list[list[tuple[float, float]]] = []
    current: list[tuple[float, float]] = []
    x = y = 0.0
    start = (0.0, 0.0)
    command = ""
    i = 0

    def numbers(count: int) -> list[float]:
        nonlocal i
        chunk = tokens[i : i + count]
        assert len(chunk) == count, f"path thiếu số sau lệnh {command!r}"
        assert all(not t.isalpha() for t in chunk), f"path thiếu số sau lệnh {command!r}"
        i += count
        return [float(t) for t in chunk]

    while i < len(tokens):
        if tokens[i].isalpha():
            command = tokens[i]
            i += 1
        elif command in ("", "Z", "z"):
            raise AssertionError(f"path có số {tokens[i]!r} đứng sau lệnh {command!r}")
        if command in "Zz":
            if current:
                rings.append(current)
                current = []
            x, y = start
            continue
        if command in "Mm":
            first, second = numbers(2)
            x, y = (first, second) if command == "M" else (x + first, y + second)
            start = (x, y)
            current = [(x, y)]
            command = "L" if command == "M" else "l"  # các cặp sau M là lệnh vẽ thẳng
        elif command in "Ll":
            first, second = numbers(2)
            x, y = (first, second) if command == "L" else (x + first, y + second)
            current.append((x, y))
        elif command in "Hh":
            (first,) = numbers(1)
            x = first if command == "H" else x + first
            current.append((x, y))
        elif command in "Vv":
            (first,) = numbers(1)
            y = first if command == "V" else y + first
            current.append((x, y))
        else:
            raise AssertionError(f"path dùng lệnh lạ {command!r}; hợp đồng chỉ có M/L/H/V/Z")
    if current:
        rings.append(current)
    return rings


def _inside(point: tuple[float, float], ring: list[tuple[float, float]]) -> bool:
    """Thuật toán tia (ray casting) thuần Python."""
    x, y = point
    inside = False
    for i, (x1, y1) in enumerate(ring):
        x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y):
            cross_x = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            if x < cross_x:
                inside = not inside
    return inside


def _inside_any(point: tuple[float, float], paths: list[str]) -> bool:
    return any(_inside(point, ring) for d in paths for ring in _parse_path(d))


def _area(ring: list[tuple[float, float]]) -> float:
    return (
        abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1], strict=True))) / 2
    )


def _largest_ring(d: str) -> list[tuple[float, float]]:
    return max(_parse_path(d), key=_area)


def _mercator_y(lat: float) -> float:
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def _frame(doc: dict[str, Any]) -> tuple[float, float, float, float, list[float]]:
    projection = str(doc.get("projection", ""))
    match = PROJECTION.search(projection)
    assert match, f"projection phải theo khuôn data-model.md 6.3, gặp: {projection!r}"
    lon0, lon1, lat0, lat1 = (float(v) for v in match.groups())
    viewbox = doc.get("viewBox")
    assert isinstance(viewbox, list), "viewBox phải là mảng"
    assert len(viewbox) == 4, "viewBox phải là [x, y, width, height]"
    return lon0, lon1, lat0, lat1, [float(v) for v in viewbox]


def _project(
    lon: float, lat: float, frame: tuple[float, float, float, float, list[float]]
) -> tuple[float, float]:
    """Chiếu kinh/vĩ độ vào hệ tọa độ của ``path`` theo khung ghi trong ``projection``."""
    lon0, lon1, lat0, lat1, (vx, vy, width, height) = frame
    top, bottom = _mercator_y(lat1), _mercator_y(lat0)
    x = vx + (lon - lon0) / (lon1 - lon0) * width
    y = vy + (top - _mercator_y(lat)) / (top - bottom) * height
    return x, y


def _province_codes() -> set[str]:
    """34 mã tỉnh sau sáp nhập: ưu tiên vn34.json, chưa có thì lấy geojson đã commit trong repo."""
    if VN34.is_file():
        codes = {str(p["code"]) for p in _read_json(VN34).get("provinces", []) if "code" in p}
        if len(codes) == 34:
            return codes
    assert COMMITTED_PROVINCE_GEOJSON.is_file(), (
        "không tìm được nguồn 34 mã tỉnh: vắng cả web/src/design/atlas/vn34.json và "
        "web/public/geo/vn-provinces.geojson"
    )
    doc = _read_json(COMMITTED_PROVINCE_GEOJSON)
    codes = {
        str(feature["properties"]["code"])
        for feature in doc["features"]
        if not feature["properties"].get("isArchipelago")
    }
    assert len(codes) == 34, f"nguồn 34 mã tỉnh trả {len(codes)} mã, không phải 34"
    return codes


def _hazard_codes() -> set[str]:
    """Danh sách mã đóng trong ``web/src/lib/vocab.ts`` (hợp đồng: data-model.md mục 5)."""
    assert VOCAB.is_file(), f"chưa có {VOCAB.relative_to(ROOT)}"
    match = re.search(
        r"(?:export\s+)?const\s+HAZARD_CODES\b[^=]*=\s*\{(.*?)\}\s*(?:as\s+const\s*)?;",
        VOCAB.read_text(encoding="utf-8"),
        re.S,
    )
    assert match, "chờ T073: chưa có hằng HAZARD_CODES trong web/src/lib/vocab.ts"
    codes = set(re.findall(r"([A-Za-z_][A-Za-z0-9_]*)\s*:", match.group(1)))
    assert codes, "HAZARD_CODES không có mã nào"
    return codes


# T066: kiểm thử script dựng trên dữ liệu tổng hợp nhỏ.


@pytest.mark.xfail(strict=True, reason="chờ F41 T071 (script dựng atlas), T071 chờ Vai A duyệt T001")
def test_merge_by_table(tmp_path: Path) -> None:
    build = _load_build()
    out = Path(build(FIXTURES / "sources_ok.toml", tmp_path))
    doc = _read_json(out)
    provinces = doc["provinces"]
    assert {p["code"] for p in provinces} == {"M1", "M2"}, (
        "phải gộp bốn tỉnh thành đúng hai đơn vị theo bảng gộp"
    )
    for province in provinces:
        ring = _largest_ring(province["path"])
        xs = [p[0] for p in ring]
        ys = [p[1] for p in ring]
        aspect = (max(xs) - min(xs)) / (max(ys) - min(ys))
        assert 1.8 <= aspect <= 2.2, (
            f"{province['code']} phải là hai ô vuông gộp ngang (aspect ~2), đo được {aspect:.2f}"
        )


@pytest.mark.xfail(strict=True, reason="chờ F41 T071 (script dựng atlas), T071 chờ Vai A duyệt T001")
def test_islands_survive_simplify(tmp_path: Path) -> None:
    build = _load_build()
    out = Path(build(FIXTURES / "sources_ok.toml", tmp_path))
    doc = _read_json(out)
    frame = _frame(doc)
    centroid = (103.51, 11.005)  # trọng tâm đảo tam giác rất nhỏ trong fixture
    point = _project(*centroid, frame)
    paths = [p["path"] for p in doc["provinces"]]
    assert _inside_any(point, paths), "đảo tam giác nhỏ phải còn sau bước làm gọn nét"
    rings = [ring for d in paths for ring in _parse_path(d)]
    assert any(_inside(point, ring) and len(set(ring)) >= 3 for ring in rings), (
        "vòng chứa đảo phải giữ tối thiểu ba đỉnh phân biệt"
    )


@pytest.mark.xfail(strict=True, reason="chờ F41 T071 (script dựng atlas), T071 chờ Vai A duyệt T001")
def test_build_is_reproducible(tmp_path: Path) -> None:
    build = _load_build()
    first = Path(build(FIXTURES / "sources_ok.toml", tmp_path / "lan-1"))
    second = Path(build(FIXTURES / "sources_ok.toml", tmp_path / "lan-2"))
    assert first.read_bytes() == second.read_bytes(), "hai lần dựng phải cho vn34.json giống nhau từng byte"
    assert (first.parent / "SOURCES.md").read_bytes() == (second.parent / "SOURCES.md").read_bytes(), (
        "hai lần dựng phải cho SOURCES.md giống nhau từng byte"
    )
    version = str(_read_json(first).get("version", ""))
    assert re.fullmatch(r"[0-9a-f]{64}", version), (
        "version phải là mã sha256 của nội dung, không có dấu thời gian"
    )


@pytest.mark.xfail(strict=True, reason="chờ F41 T071 (script dựng atlas), T071 chờ Vai A duyệt T001")
def test_refuses_unlisted_licence(tmp_path: Path) -> None:
    build = _load_build()
    out_dir = tmp_path / "ket-qua"
    with pytest.raises((SystemExit, RuntimeError, ValueError)):
        build(FIXTURES / "sources_nc.toml", out_dir)
    assert not (out_dir / "vn34.json").exists(), "giấy phép ngoài danh sách thì không được ghi tệp atlas"


# T070: danh sách đảo ven bờ phải khớp hình tỉnh đang có trong kho, để ca T067 đối chiếu được với vn34.json.


def test_islands_checklist_matches_committed_geometry() -> None:
    islands = json.loads(ISLANDS_CHECKLIST.read_text(encoding="utf-8"))
    assert len(islands) >= 10, "danh sách đảo ven bờ phải có tối thiểu 10 đảo"
    assert len({island["name"] for island in islands}) == len(islands), "tên đảo phải không trùng"

    parts = {
        str(feature["properties"]["code"]): list(getattr(geometry, "geoms", [geometry]))
        for feature in _read_json(COMMITTED_PROVINCE_GEOJSON)["features"]
        if not feature["properties"].get("isArchipelago")
        for geometry in [shape(feature["geometry"])]
    }
    seen: set[tuple[str, int]] = set()
    for island in islands:
        code = island["province_code"]
        polygons = parts[code]
        mainland = max(range(len(polygons)), key=lambda i: polygons[i].area)
        point = Point(island["lon"], island["lat"])
        hit = next((i for i, polygon in enumerate(polygons) if polygon.contains(point)), None)
        assert hit is not None, f"{island['name']}: điểm nằm ngoài hình tỉnh {code}"
        assert hit != mainland, f"{island['name']}: điểm rơi vào đất liền của tỉnh {code}"
        assert (code, hit) not in seen, f"{island['name']}: trùng mảnh với một đảo khác"
        seen.add((code, hit))


# T067: kiểm thử tệp atlas và tệp cấp độ rủi ro đã commit.


@pytest.mark.xfail(strict=True, reason="chờ F41 T071 (script dựng atlas), T071 chờ Vai A duyệt T001")
def test_committed_atlas_complete() -> None:
    assert VN34.is_file(), "chờ T071: chưa có web/src/design/atlas/vn34.json"
    doc = _read_json(VN34)
    provinces = doc["provinces"]
    assert len(provinces) == 34, f"vn34.json phải có đúng 34 tỉnh, có {len(provinces)}"
    assert len({p["code"] for p in provinces}) == 34, "mã tỉnh phải không trùng"
    for province in provinces:
        assert province.get("name"), "mỗi tỉnh phải có name"
        assert province.get("path"), "mỗi tỉnh phải có path"

    archipelagos = doc["archipelagos"]
    assert len(archipelagos) == 2, f"phải có đúng 2 quần đảo, có {len(archipelagos)}"
    hoang_sa = next((a for a in archipelagos if "Hoàng Sa" in a.get("name", "")), None)
    truong_sa = next((a for a in archipelagos if "Trường Sa" in a.get("name", "")), None)
    assert hoang_sa is not None, "phải có quần đảo Hoàng Sa mang tên tiếng Việt"
    assert truong_sa is not None, "phải có quần đảo Trường Sa mang tên tiếng Việt"
    assert str(hoang_sa["province_code"]) == "48", "Hoàng Sa phải gắn mã tỉnh Đà Nẵng (48)"
    assert str(truong_sa["province_code"]) == "56", "Trường Sa phải gắn mã tỉnh Khánh Hòa (56)"

    sea_labels = doc.get("sea_labels") or []
    assert any(
        "Biển Đông" in (label if isinstance(label, str) else label.get("name", "")) for label in sea_labels
    ), "sea_labels phải có nhãn Biển Đông"

    assert ISLANDS_CHECKLIST.is_file(), "chờ T070: chưa có data/tools/atlas/islands_checklist.json"
    checklist = json.loads(ISLANDS_CHECKLIST.read_text(encoding="utf-8"))
    assert isinstance(checklist, list), "danh sách đảo ven bờ phải là mảng"
    assert len(checklist) >= 10, "danh sách đảo ven bờ phải có tối thiểu 10 đảo"
    frame = _frame(doc)
    paths = [p["path"] for p in provinces] + [a["path"] for a in archipelagos]
    for island in checklist:
        point = _project(float(island["lon"]), float(island["lat"]), frame)
        assert _inside_any(point, paths), f"đảo {island.get('name', '?')} nằm ngoài mọi hình của vn34.json"

    assert len(gzip.compress(VN34.read_bytes())) <= MAX_ATLAS_GZIP_BYTES, (
        "vn34.json phải ≤ 400 KB sau nén gzip"
    )
    assert SOURCES_MD.is_file(), "phải có web/src/design/atlas/SOURCES.md"
    assert SOURCES_MD.stat().st_size > 0, "SOURCES.md không được rỗng"


@pytest.mark.xfail(strict=True, reason="chờ F41 T071 (script dựng atlas), T071 chờ Vai A duyệt T001")
def test_no_foreign_sea_names() -> None:
    assert VN34.is_file(), "chờ T071: chưa có web/src/design/atlas/vn34.json"
    text = VN34.read_text(encoding="utf-8").lower()
    for foreign in ("paracel", "spratly", "south china sea"):
        assert foreign not in text, f"vn34.json không được chứa tên biển/quần đảo ngoại lai {foreign!r}"


def test_province_risk_file_valid() -> None:
    assert PROVINCE_RISK.is_file(), "chờ T073: chưa có web/src/design/atlas/province-risk.json"
    doc = _read_json(PROVINCE_RISK)
    assert doc.get("kind") == "mo_phong", "kind phải là mo_phong ở GĐ1"
    assert doc.get("scenario_id") == "S1-dong-dak-lak-2025-11", "scenario_id phải trùng mã kịch bản S1"
    for field in ("version", "source", "attribution", "data_time"):
        value = doc.get(field)
        assert isinstance(value, str), f"trường {field} phải là chuỗi"
        assert value.strip(), f"trường {field} phải khác rỗng"

    data_time = datetime.fromisoformat(doc["data_time"])
    assert data_time.tzinfo is not None, "data_time phải có múi giờ"
    scenario = _read_json(S1_SCENARIO)
    assert (
        datetime.fromisoformat(scenario["base_time"])
        <= data_time
        <= datetime.fromisoformat(scenario["end_time"])
    ), "data_time phải nằm trong dòng thời gian của kịch bản S1"

    province_codes = _province_codes()
    hazard_codes = _hazard_codes()
    entries = doc.get("entries")
    assert isinstance(entries, list), "entries phải là mảng"
    assert entries, "entries phải có ít nhất một dòng"
    seen: set[tuple[str, str]] = set()
    for entry in entries:
        code = str(entry["province_code"])
        hazard = str(entry["hazard"])
        level = entry["level"]
        assert code in province_codes, f"province_code {code} không thuộc 34 tỉnh"
        assert isinstance(level, int), "level phải là số nguyên"
        assert not isinstance(level, bool), "level phải là số nguyên, không phải true/false"
        assert 1 <= level <= 5, f"level {level} ngoài 1–5 (không có cấp 0)"
        assert hazard in hazard_codes, f"hazard {hazard} không thuộc danh sách HAZARD_CODES"
        pair = (code, hazard)
        assert pair not in seen, f"cặp ({code}, {hazard}) bị trùng"
        seen.add(pair)

    dak_lak = [e for e in entries if str(e["province_code"]) == "66"]
    assert dak_lak, "kịch bản S1 phải có dòng cho Đắk Lắk"
    assert any(e["level"] in (3, 4) and e["hazard"] in {"lu", "ngap_lut"} for e in dak_lak), (
        "Đắk Lắk phải ở cấp 3 hoặc 4 với loại thiên tai lũ/ngập lụt"
    )
