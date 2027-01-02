"""Nạp gói dữ liệu sa bàn (F40 T016): đối chiếu mã kiểm với manifest rồi giữ lưới HAND trong bộ nhớ.

HAND là độ cao so với lòng sông gần nhất (cm). Gói do ``data/tools/sandbox/build.py`` dựng và không nằm trong Git.
Lưới cả khu vực chừng 28 MB nên đọc hẳn vào bộ nhớ: tệp đang ánh xạ thì Windows không cho dựng lại gói khi máy chủ chạy.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from cuunan.sandbox.models import SandboxDataset

NODATA = -32768
BUILD_VI = (
    "Dựng một lần khi có mạng: chạy data/tools/sandbox/fetch_dem.py rồi data/tools/sandbox/build.py "
    "(hướng dẫn ở data/sandbox/README.md)."
)


class SandboxDataError(RuntimeError):
    """Gói dữ liệu thiếu hoặc hỏng. Chỉ sa bàn dừng; bàn trực không bị ảnh hưởng."""

    def __init__(self, code: str, message_vi: str) -> None:
        super().__init__(message_vi)
        self.code = code


@dataclass(frozen=True)
class SandboxData:
    dataset: SandboxDataset
    hand: np.ndarray  # int16, hàng từ Bắc xuống Nam
    west: float
    north: float
    cell_deg: float

    @classmethod
    def load(cls, folder: Path) -> SandboxData:
        manifest = folder / "manifest.json"
        if not manifest.exists():
            raise SandboxDataError("sandbox_data_missing", f"Máy này chưa có dữ liệu sa bàn. {BUILD_VI}")
        try:
            dataset = SandboxDataset.model_validate_json(manifest.read_text(encoding="utf-8"))
            raw = {name: (folder / name).read_bytes() for name in ("hand_cm.npy", "hand_transform.json")}
            for name, content in raw.items():
                if hashlib.sha256(content).hexdigest() != dataset.files.get(name):
                    raise ValueError(f"{name} không khớp mã kiểm")
            t: dict[str, Any] = json.loads(raw["hand_transform.json"])
            hand = np.load(io.BytesIO(raw["hand_cm.npy"]), allow_pickle=False)
            if t["crs"] != "EPSG:4326" or hand.shape != (t["rows"], t["cols"]) or hand.dtype != np.int16:
                raise ValueError("lưới HAND không khớp hand_transform.json")
            return cls(dataset, hand, float(t["west"]), float(t["north"]), float(t["cell_deg"]))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise SandboxDataError(
                "sandbox_data_invalid",
                f"Dữ liệu sa bàn trên máy này hỏng (mã kiểm hoặc định dạng): {exc}. {BUILD_VI}",
            ) from exc

    def index(self, lat: float, lon: float) -> tuple[int, int] | None:
        """(hàng, cột) của ô chứa điểm; ``None`` khi ngoài khu vực."""
        r = math.floor((self.north - lat) / self.cell_deg)
        c = math.floor((lon - self.west) / self.cell_deg)
        return (r, c) if 0 <= r < self.hand.shape[0] and 0 <= c < self.hand.shape[1] else None

    def span(self, west: float, south: float, east: float, north: float) -> tuple[slice, slice]:
        """Các hàng, cột có TÂM ô nằm trong khung, đã kẹp vào lưới."""

        def clip(value: float, limit: int) -> int:
            return min(max(math.ceil(value - 0.5), 0), limit)

        rows, cols = self.hand.shape
        return (
            slice(
                clip((self.north - north) / self.cell_deg, rows),
                clip((self.north - south) / self.cell_deg, rows),
            ),
            slice(
                clip((west - self.west) / self.cell_deg, cols), clip((east - self.west) / self.cell_deg, cols)
            ),
        )

    def centres(self, rows: slice, cols: slice) -> tuple[np.ndarray, np.ndarray]:
        """(vĩ độ từng hàng, kinh độ từng cột) của tâm ô."""
        return (
            self.north - (np.arange(rows.start, rows.stop) + 0.5) * self.cell_deg,
            self.west + (np.arange(cols.start, cols.stop) + 0.5) * self.cell_deg,
        )
