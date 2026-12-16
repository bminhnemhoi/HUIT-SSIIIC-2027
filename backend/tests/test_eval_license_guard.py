"""Kiểm thử chặn dữ liệu phi thương mại (CC BY-NC) nằm ngoài eval/ (F24 T015, AC-F24-15)."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

_NC_OR_UNCLEAR = re.compile(
    r"cc[\s-]*by[\s-]*nc|phi thương mại|non[\s-]*commercial|giấy phép chưa rõ|chưa xác định giấy phép",
    re.IGNORECASE,
)


_SKIP_DIRS = frozenset({".venv", "node_modules", ".next", "__pycache__", ".git", ".pytest_cache"})


def _find_disallowed_nc_files(repo_root: Path) -> list[str]:
    """Quét mọi tệp NGUON.md / LICENSE* / datasheet.md ngoài eval/ để chặn dữ liệu NC (AGENTS mục 5)."""
    hits: list[str] = []
    scan_dirs = [repo_root / "data", repo_root / "backend", repo_root / "web"]
    for base in scan_dirs:
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if any(part in _SKIP_DIRS for part in path.parts):
                continue
            if not path.is_file():
                continue
            name_low = path.name.lower()
            if name_low in {"nguon.md", "license", "license.md", "license.txt", "datasheet.md"}:
                text = path.read_text(encoding="utf-8", errors="ignore")
                if _NC_OR_UNCLEAR.search(text):
                    hits.append(path.relative_to(repo_root).as_posix())
    return hits


def test_nc_data_only_in_eval(tmp_path):
    # 1. Trên repo thật: không có tệp NC / chưa rõ giấy phép nằm ngoài eval/
    assert _find_disallowed_nc_files(ROOT) == []
    # 2. Thư mục eval/external/NGUON.md phải tồn tại và khai rõ giấy phép
    nguon = ROOT / "eval" / "external" / "NGUON.md"
    assert nguon.exists(), "thiếu eval/external/NGUON.md (F24 T023)"
    content = nguon.read_text(encoding="utf-8")
    assert "CC BY-NC" in content or "phi thương mại" in content.lower()
    assert "eval/" in content

    # 3. Đặt tệp mẫu CC BY-NC vào data/ trong thư mục tạm → phải bị chặn
    bad_data = tmp_path / "data" / "external_sample"
    bad_data.mkdir(parents=True)
    (bad_data / "NGUON.md").write_text("Nguồn: CrisisMMD — giấy phép CC BY-NC-SA 4.0\n", encoding="utf-8")
    assert _find_disallowed_nc_files(tmp_path) == ["data/external_sample/NGUON.md"]
