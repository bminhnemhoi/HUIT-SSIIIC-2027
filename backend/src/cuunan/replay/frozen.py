"""Tập giữ riêng chỉ được chấm khi mọi tệp khớp sổ đóng băng ``eval/FROZEN.md`` (F04 T033, AC-F04-18).

``eval/freeze.py`` (F24) ghi và kiểm sổ. Mô-đun này chỉ đọc sổ, để bộ chấm của trình phát lại không phụ thuộc ``eval/``.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from cuunan.replay.scenario import Scenario, list_scenarios

HELD_OUT = "giu_rieng"
_ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([0-9a-fA-F]{64})\s*\|")


class FrozenMismatchError(ValueError):
    """Kịch bản giữ riêng chưa có trong sổ đóng băng, hoặc tệp đã khác bản được đóng băng."""


def register_path(data_dir: Path) -> Path:
    return data_dir.parent / "eval" / "FROZEN.md"


def frozen_files(register: Path) -> dict[str, str]:
    """Đường dẫn trong repo → SHA-256 (tính theo xuống dòng LF) của mọi tệp có trong sổ."""
    if not register.exists():
        return {}
    rows = (_ROW.match(line.strip()) for line in register.read_text(encoding="utf-8").splitlines())
    return {m.group(1): m.group(2).lower() for m in rows if m}


def is_held_out(data_dir: Path, scenario_id: str) -> bool:
    """Tập giữ riêng theo ``dataset_role`` hoặc có tên trong sổ, như ``require_frozen``. Không đọc tin hay nhãn.

    ``scenario.json`` không đọc được thì coi là không phải: ``load_scenario`` vẫn từ chối kịch bản hỏng đó."""
    try:
        meta = json.loads(
            (data_dir / "scenarios" / scenario_id / "scenario.json").read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        meta = None
    if isinstance(meta, dict) and meta.get("dataset_role") == HELD_OUT:
        return True
    prefix = f"data/scenarios/{scenario_id}/"
    return any(name.startswith(prefix) for name in frozen_files(register_path(data_dir)))


def playable_scenarios(data_dir: Path) -> list[str]:
    """Kịch bản phát được ở màn Diễn tập: mọi kịch bản trừ tập giữ riêng, để dành cho một lần đo."""
    return [name for name in list_scenarios(data_dir) if not is_held_out(data_dir, name)]


def _sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def require_frozen(data_dir: Path, scenario: Scenario) -> bool | None:
    """``True`` khi kịch bản giữ riêng khớp sổ, ``None`` khi kịch bản không phải tập giữ riêng; còn lại ném lỗi.

    Kịch bản có tên trong sổ thì luôn bị kiểm, kể cả khi vai trò trong ``scenario.json`` đã bị sửa. Kiểm mọi tệp của
    thư mục trừ ``*.md``: đội, tên cũ và vùng ngập của kịch bản cũng làm đổi kết quả chấm.
    """
    prefix = f"data/scenarios/{scenario.scenario_id}/"
    expected = {k: v for k, v in frozen_files(register_path(data_dir)).items() if k.startswith(prefix)}
    if not expected and scenario.meta.get("dataset_role") != HELD_OUT:
        return None
    if not expected:
        raise FrozenMismatchError(
            f"Kịch bản giữ riêng {scenario.scenario_id} chưa có trong sổ đóng băng eval/FROZEN.md: không chấm"
        )
    folder = data_dir / "scenarios" / scenario.scenario_id
    actual = {
        prefix + f.relative_to(folder).as_posix(): _sha256_lf(f)
        for f in folder.rglob("*")
        if f.is_file() and f.suffix != ".md"
    }
    bad = sorted(k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k))
    if bad:
        raise FrozenMismatchError(
            f"Kịch bản giữ riêng {scenario.scenario_id} khác sổ đóng băng eval/FROZEN.md, không chấm: "
            + ", ".join(k.removeprefix(prefix) for k in bad)
        )
    return True
