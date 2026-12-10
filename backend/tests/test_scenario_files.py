"""F04 T018 (AC-F04-13): bộ kiểm kịch bản chạy như một tiến trình con trên thư mục S1 và báo ĐẠT."""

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
