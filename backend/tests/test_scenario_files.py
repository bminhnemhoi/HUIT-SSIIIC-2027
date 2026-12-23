"""F04 T018 (AC-F04-13): bộ kiểm kịch bản chạy như một tiến trình con trên thư mục S1 và báo ĐẠT."""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CHECKER = REPO / "data" / "tools" / "check_scenario.py"
S1_DIR = REPO / "data" / "scenarios" / "S1-dong-dak-lak-2025-11"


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
