"""F04 US5 và AC-F04-13: bộ kiểm kịch bản, mã hộ trong nhãn, tập giữ riêng và cỡ bộ kịch bản S1 đến S4.

Trên S2 và S4 chỉ đọc tên trường, số đếm và băm: không chấm, không in tin hay nhãn (``eval/PROTOCOL.md`` mục 2).
"""

import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CHECKER = REPO / "data" / "tools" / "check_scenario.py"
SCENARIOS = REPO / "data" / "scenarios"
S1_DIR = SCENARIOS / "S1-dong-dak-lak-2025-11"
S3_DIR = SCENARIOS / "S3-lu-mien-trung-2025-10"


@pytest.mark.skipif(not (CHECKER.exists() and S1_DIR.exists()), reason="chưa có S1 hoặc bộ kiểm kịch bản")
def test_s1_passes_scenario_checker():
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    out = subprocess.run(
        [sys.executable, str(CHECKER), str(S1_DIR)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=120,
        check=False,
    )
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
