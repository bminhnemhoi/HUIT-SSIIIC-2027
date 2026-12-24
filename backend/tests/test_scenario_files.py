"""F04 US5 và AC-F04-13: bộ kiểm kịch bản, mã hộ trong nhãn, tập giữ riêng và cỡ bộ kịch bản S1 đến S4.

Trên S2 và S4 chỉ đọc tên trường, số đếm và băm: không chấm, không in tin hay nhãn (``eval/PROTOCOL.md`` mục 2).
"""

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

import pytest
from shapely.geometry import Point, shape
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

from cuunan.geo.grid import cell_center, cell_of, parse_cell_id
from cuunan.replay.frozen import frozen_files, require_frozen
from cuunan.replay.scenario import Scenario

REPO = Path(__file__).resolve().parents[2]
CHECKER = REPO / "data" / "tools" / "check_scenario.py"
SCENARIOS = REPO / "data" / "scenarios"
S1_DIR = SCENARIOS / "S1-dong-dak-lak-2025-11"
S3_DIR = SCENARIOS / "S3-lu-mien-trung-2025-10"
S2_DIR = SCENARIOS / "S2-yagi-bac-bo-2024-09"  # giữ riêng: chỉ đếm và băm
S4_DIR = SCENARIOS / "S4-ngap-ha-noi-2025-09"  # giữ riêng: chỉ đếm và băm
S5_DIR = SCENARIOS / "S5-anh-kem-tin-2025-11"  # phát triển, có ảnh (F21 T040)


def _run_checker(folder: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(
        [sys.executable, str(CHECKER), str(folder)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=120,
        check=False,
    )


@pytest.mark.skipif(not (CHECKER.exists() and S1_DIR.exists()), reason="chưa có S1 hoặc bộ kiểm kịch bản")
def test_s1_passes_scenario_checker():
    out = _run_checker(S1_DIR)
    assert out.returncode == 0, out.stdout[-2000:] + out.stderr[-2000:]
    assert "Kết quả kiểm tra: ĐẠT (0 lỗi, phân bố đạt)" in out.stdout


def _checker_module():
    spec = importlib.util.spec_from_file_location("check_scenario", CHECKER)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.skipif(not CHECKER.exists(), reason="chưa có bộ kiểm kịch bản")
@pytest.mark.parametrize(
    ("extra", "problems"),
    [
        ({}, []),
        ({"observer_id": "OBS-012", "source_kind": "gian_tiep"}, []),
        ({"observer_id": "0900000001"}, ["observer_id"]),
        ({"source_kind": "nghe_noi"}, ["source_kind"]),
    ],
    ids=["khong_co", "hop_le", "bi_danh_sai", "loai_sai"],
)
def test_source_labels_are_optional_and_checked(extra, problems):
    """F10 T025: ``observer_id`` và ``source_kind`` là nhãn tùy chọn; có thì phải đúng dạng."""
    errors: list[str] = []
    _checker_module()._check_source_labels({"msg_id": "S2-0001", **extra}, errors)
    assert [field for field in problems if any(field in e for e in errors)] == problems
    assert len(errors) == len(problems)


# --- T027 (AC-F04-17): mã hộ trong nhãn của S1 và S3 -------------------------------------------------------------------
def _rows(folder: Path, name: str) -> dict[str, dict]:
    lines = (folder / name).read_text(encoding="utf-8").splitlines()
    return {r["msg_id"]: r for r in map(json.loads, lines)}


@pytest.mark.parametrize(
    ("folder", "neighbours"),
    [
        # khu phố 3 Phú Lâm; thôn 5 Hòa Thịnh (tin gộp hai hộ và tin về nhà kế bên)
        (S1_DIR, [("S1-0003", "S1-0072"), ("S1-0020", "S1-0040")]),
        # phường Cẩm Nam; hai nhà hàng xóm ở Quảng Thành
        (S3_DIR, [("S3-0047", "S3-0082"), ("S3-0021", "S3-0031")]),
    ],
    ids=["S1", "S3"],
)
def test_labels_have_household_id(folder, neighbours):
    labels = _rows(folder, "labels.jsonl")
    assert [mid for mid, row in labels.items() if "household_id" not in row] == []
    by_incident = defaultdict(set)
    for row in labels.values():
        by_incident[row["incident_id"]].add(row["household_id"])
    assert [inc for inc, homes in by_incident.items() if len(homes) != 1] == []
    general = [row for row in labels.values() if row["household_id"] is None]
    assert general
    assert [r["msg_id"] for r in general if "Không gắn với một hộ" not in r["notes"]] == []
    for a, b in neighbours:
        assert labels[a]["ward_code"] == labels[b]["ward_code"]
        assert None not in (labels[a]["household_id"], labels[b]["household_id"])
        assert labels[a]["household_id"] != labels[b]["household_id"]


@pytest.mark.xfail(strict=True, reason="chưa kịch bản nào có một số điện thoại báo cho hai hộ (F04 T053)")
@pytest.mark.parametrize("folder", [S1_DIR, S3_DIR], ids=["S1", "S3"])
def test_one_phone_reports_for_two_households(folder):
    labels = _rows(folder, "labels.jsonl")
    homes = defaultdict(set)
    for mid, row in _rows(folder, "messages.jsonl").items():
        for phone in re.findall(r"0900\D?000\D?\d{3}", row["text"]):
            homes[re.sub(r"\D", "", phone)].add(labels[mid]["household_id"])
    assert homes  # có số điện thoại để xét
    assert max(len(found - {None}) for found in homes.values()) >= 2


# --- T030: bộ kiểm báo lỗi khi nhãn thiếu mã hộ --------------------------------------------------------------------------
def _check_households(rows: list[dict], *, frozen: bool = False) -> tuple[list[str], list[str]]:
    base = {"notes": "ghi chú", "incident_id": "S1-I-001", "household_id": "S1-H-001"}
    labels = [
        {k: v for k, v in {**base, "msg_id": f"S1-{i:04d}", **row}.items() if v != "BỎ"}
        for i, row in enumerate(rows, 1)
    ]
    errors, warnings = [], []
    _checker_module().check_households(labels, errors, warnings, frozen=frozen)
    return errors, warnings


@pytest.mark.parametrize(
    ("rows", "problem"),
    [
        ([{}, {"household_id": None, "incident_id": "S1-I-002"}], None),
        ([{"household_id": "BỎ"}], "thiếu household_id"),
        ([{"household_id": "S1-HH-0001"}], "sai định dạng"),  # mã của sổ hộ, không phải mã trong nhãn
        ([{"household_id": None, "notes": " "}], "ghi chú lý do"),
        ([{}, {"household_id": "S1-H-002"}], "nhiều mã hộ"),
    ],
    ids=["hop_le", "thieu", "sai_dang", "rong_khong_ly_do", "mot_su_vu_hai_ho"],
)
def test_checker_reports_household_problems(rows, problem):
    errors, warnings = _check_households(rows)
    assert warnings == []
    assert len(errors) == (0 if problem is None else 1)
    assert problem is None or problem in errors[0]


def test_frozen_labels_without_household_id_are_reported_not_hidden():
    """Nhãn đã đóng băng không sửa được nữa: bộ kiểm nói rõ còn thiếu bao nhiêu, không báo lỗi và không im lặng."""
    errors, warnings = _check_households([{"household_id": "BỎ"}, {"household_id": "BỎ"}], frozen=True)
    assert errors == []
    assert len(warnings) == 1
    assert "2/2 nhãn chưa có household_id" in warnings[0]


def test_only_the_registered_bytes_count_as_frozen(tmp_path):
    folder = tmp_path / "data" / "scenarios" / "S9-thu"
    folder.mkdir(parents=True)
    labels = folder / "labels.jsonl"
    labels.write_bytes(b"{}\n")
    frozen = _checker_module().labels_are_frozen
    assert not frozen(folder)  # chưa có sổ
    register = tmp_path / "eval" / "FROZEN.md"
    register.parent.mkdir()
    digest = hashlib.sha256(b"{}\n").hexdigest()
    register.write_text(f"| data/scenarios/S9-thu/labels.jsonl | {digest} | | | |\n", encoding="utf-8")
    assert frozen(folder)
    labels.write_bytes(b"{}\r\n")  # git đổi xuống dòng theo máy
    assert frozen(folder)
    labels.write_bytes(b"{} \n")
    assert not frozen(folder)


# --- T028 (AC-F04-18): tập giữ riêng -----------------------------------------------------------------------------------
def _meta(folder: Path) -> dict:
    return json.loads((folder / "scenario.json").read_text(encoding="utf-8"))


def _count(folder: Path, name: str) -> int:
    return len((folder / name).read_text(encoding="utf-8").splitlines())


@pytest.mark.parametrize("folder", [S2_DIR, S4_DIR], ids=["S2", "S4"])
def test_held_out_scenarios_match_the_register(folder):
    """Tin và nhãn có trong sổ, mọi tệp khớp băm. Kịch bản đưa vào hàm kiểm không mang tin nào, để không lộ khi đỏ."""
    meta = _meta(folder)
    assert meta["dataset_role"] == "giu_rieng"
    registered = frozen_files(REPO / "eval" / "FROZEN.md").keys()
    needed = {f"data/scenarios/{folder.name}/{name}" for name in ("messages.jsonl", "labels.jsonl")}
    assert sorted(needed - registered) == []
    empty = Scenario(folder.name, datetime(2026, 1, 1, tzinfo=UTC), [], {}, {"dataset_role": "giu_rieng"})
    assert require_frozen(REPO / "data", empty) is True


def _label_values(folder: Path, key: str) -> list:
    """Giá trị một trường của các tin sai, không kèm mã tin hay nội dung."""
    return [row.get(key) for row in _rows(folder, "labels.jsonl").values() if row["is_false_or_stale"]]


def test_s2_has_false_messages():
    assert len(_label_values(S2_DIR, "is_false_or_stale")) == 8


@pytest.mark.xfail(
    strict=True, reason="nhãn S2 không ghi loại tin sai, chưa chứng minh đủ bốn loại (F04 T031)"
)
def test_s2_has_the_four_kinds_of_false_message():
    kinds = set(_label_values(S2_DIR, "false_kind"))
    assert kinds >= {"tin_cu", "chia_se_lai", "nhan_dong_loat", "khai_khong"}


@pytest.mark.xfail(strict=True, reason="chưa có người gán nhãn thứ hai, chưa có kappa cho S2 (F04 T032)")
def test_s2_labels_have_a_second_annotator_and_kappa():
    meta = _meta(S2_DIR)
    assert meta["label_review_status"] == "DA_RA_SOAT"
    assert -1 <= meta["kappa"] <= 1


def test_label_status_is_the_same_as_the_documents_say():
    """Nhãn S1 đến S4 do AI đề xuất, chưa có người thứ hai rà. Khi điều đó đổi thì sửa spec cùng lúc với số ở đây."""
    status = {f.name[:2]: _meta(f).get("label_review_status") for f in (S1_DIR, S2_DIR, S3_DIR, S4_DIR)}
    assert status == dict.fromkeys(("S1", "S2", "S3", "S4"), "CHUA_RA_SOAT")


# --- T029 (AC-F04-19): cỡ bộ kịch bản và bộ kiểm ------------------------------------------------------------------------
SIZES = {S1_DIR: 77, S2_DIR: 109, S3_DIR: 120, S4_DIR: 108}


def test_s1_to_s4_sizes_and_checker():
    found = sorted(p.name for p in SCENARIOS.iterdir() if p.is_dir())
    assert found == sorted(folder.name for folder in (*SIZES, S5_DIR))
    counted = {f.name: (_count(f, "messages.jsonl"), _count(f, "labels.jsonl")) for f in SIZES}
    assert counted == {f.name: (n, n) for f, n in SIZES.items()}
    assert 300 <= sum(SIZES.values()) <= 1000  # khoảng dự kiến của AC-F04-19 (tổng 414)
    for folder in SIZES:
        out = _run_checker(folder)
        errors = re.findall(r"Kết quả kiểm tra: ĐẠT \((\d+) lỗi", out.stdout)
        result = (folder.name, out.returncode, errors)  # chỉ tên, mã thoát và số lỗi: S2, S4 không được in ra
        assert result == (folder.name, 0, ["0"])


# --- Sổ hộ và lớp số nhà tổng hợp của S1 (data/tools/gen_households.py) ------------------------------------------------
GENERATOR = REPO / "data" / "tools" / "gen_households.py"


def _generator_module():
    spec = importlib.util.spec_from_file_location("gen_households", GENERATOR)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _commune_shapes() -> dict[str, BaseGeometry]:
    data = json.loads((REPO / "data" / "reference" / "communes.geojson").read_text(encoding="utf-8"))
    return {f["properties"]["commune_code"]: shape(f["geometry"]) for f in data["features"]}


def test_s1_register_has_no_household_at_sea():
    """Sáu hộ của phường Hòa Hiệp từng nằm ngoài biển: vùng ngập minh họa của phường lấn ra khỏi bờ."""
    communes = _commune_shapes()
    land = unary_union(list(communes.values()))
    rows = json.loads((S1_DIR / "households.json").read_text(encoding="utf-8"))["households"]
    assert len(rows) == 132
    assert [h["household_id"] for h in rows if not land.covers(Point(h["lon"], h["lat"]))] == []
    moved = ["S1-HH-0085", "S1-HH-0088", "S1-HH-0092", "S1-HH-0094", "S1-HH-0095", "S1-HH-0096"]
    points = {h["household_id"]: (h["lon"], h["lat"]) for h in rows if h["household_id"] in moved}
    assert all(communes["22261"].covers(Point(p)) for p in points.values())
    assert len(set(points.values())) == len(moved)  # hai hộ không trùng một điểm


def test_s1_building_cells_are_on_land_or_hold_a_household():
    """Ô không có đất thì không có nhà: bản đồ vùng im lặng không được tô ô ngoài biển."""
    land = unary_union(list(_commune_shapes().values()))
    rows = json.loads((S1_DIR / "households.json").read_text(encoding="utf-8"))["households"]
    lived_in = {cell_of(h["lat"], h["lon"]) for h in rows}
    cells = json.loads((S1_DIR / "building_cells.json").read_text(encoding="utf-8"))["cells"]
    at_sea = []
    for c in cells:
        cell = parse_cell_id(c["cell_id"])
        assert cell is not None
        lat, lon = cell_center(cell)
        if cell not in lived_in and not land.covers(Point(lon, lat)):
            at_sea.append(c["cell_id"])
    assert at_sea == []


def test_s1_register_is_what_the_generator_writes(tmp_path, monkeypatch, capsys):
    """Hai tệp chỉ đổi qua script: chạy lại phải ra đúng từng ký tự của bản trong repo."""
    gen = _generator_module()
    out = tmp_path / "S1"
    out.mkdir()
    (out / "scenario.json").write_bytes((S1_DIR / "scenario.json").read_bytes())
    monkeypatch.setattr(gen, "ROOT", tmp_path)
    monkeypatch.setattr(gen, "SCENARIO", out)
    gen.main()
    for name in ("households.json", "building_cells.json"):
        assert (out / name).read_text(encoding="utf-8") == (S1_DIR / name).read_text(encoding="utf-8"), name


# --- S5 (F21 T040): tập phát triển có ảnh, không thuộc bốn kịch bản của AC-F04-19 --------------------------------------
def test_s5_is_a_development_set_and_says_so():
    meta = _meta(S5_DIR)
    assert (meta["dataset_role"], meta["label_review_status"]) == ("phat_trien", "CHUA_RA_SOAT")
    sheet = (S5_DIR / "datasheet.md").read_text(encoding="utf-8")
    assert "Tập PHÁT TRIỂN" in sheet
    assert "không bao giờ" in sheet
    register = frozen_files(REPO / "eval" / "FROZEN.md")
    assert [name for name in register if S5_DIR.name in name] == []
    out = _run_checker(S5_DIR)
    assert (out.returncode, "ĐẠT (0 lỗi, phân bố đạt)" in out.stdout) == (0, True), out.stdout[-2000:]


def test_s5_text_files_are_what_the_builder_writes(tmp_path, monkeypatch):
    path = REPO / "data" / "tools" / "build_s5.py"
    spec = importlib.util.spec_from_file_location("build_s5", path)
    assert spec is not None
    assert spec.loader is not None
    monkeypatch.syspath_prepend(str(path.parent))
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    folder = tmp_path / S5_DIR.name
    shutil.copytree(S5_DIR, folder)
    monkeypatch.setattr(builder, "OUT", folder)
    builder.build(draw=False)
    for name in ("messages.jsonl", "labels.jsonl", "image_labels.jsonl", "scenario.json", "datasheet.md"):
        assert (folder / name).read_text("utf-8") == (S5_DIR / name).read_text("utf-8"), name


SHA_X = hashlib.sha256(b"x").hexdigest()


@pytest.mark.parametrize(
    ("item", "problem"),
    [
        ({"kind": "image", "uri": "synthetic://S1/media/a.jpg"}, None),
        ({"kind": "image", "uri": "images/a.png", "sha256": SHA_X}, None),
        ({"kind": "image", "uri": "images/a.png", "sha256": "0" * 64}, "sha256"),
        ({"kind": "image", "uri": "images/b.png", "sha256": SHA_X}, "không thấy ảnh"),
        ({"kind": "image", "uri": "../ngoai.png", "sha256": SHA_X}, "trong thư mục kịch bản"),
        ({"kind": "video", "uri": "images/a.png", "sha256": SHA_X}, "synthetic://"),
        ({"kind": "image", "uri": ""}, "synthetic://"),
    ],
    ids=["giu_cho", "tep_that", "sai_bam", "thieu_tep", "ngoai_thu_muc", "video", "rong"],
)
def test_checker_accepts_only_pictures_with_the_declared_hash(tmp_path, item, problem):
    folder = tmp_path / "S9"
    (folder / "images").mkdir(parents=True)
    (folder / "images" / "a.png").write_bytes(b"x")
    (tmp_path / "ngoai.png").write_bytes(b"x")
    errors: list[str] = []
    _checker_module().check_media("S9-0001", item, folder, errors)
    assert len(errors) == (0 if problem is None else 1)
    assert problem is None or problem in errors[0]
