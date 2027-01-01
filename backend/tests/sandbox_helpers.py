"""Gói sa bàn nhỏ dựng trong kiểm thử (F40): lưới 324 × 432 ô quanh vùng ngập của đồ gá, không cần tải gì.

Sông chạy dọc ở cột 216; HAND tăng 2 cm mỗi ô về hai phía. Bốn cột đầu không có dữ liệu. ``at(cm)`` cho một tọa độ có đúng
HAND đó, ``at(cm, lat)`` để chọn vĩ độ (vùng ngập của đồ gá: vĩ 12.86–12.92, kinh 109.22–109.30, tức HAND tới 288 cm)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

WEST, NORTH, CELL = 109.20, 12.94, 1 / 3600
ROWS, COLS, STREAM = 324, 432, 216
NODATA = -32768
CM_PER_COL = 2
FLOOD_EDGE_CM = 288  # HAND ở ranh đông của vùng ngập đồ gá


def grid() -> np.ndarray:
    hand = np.abs(np.arange(COLS) - STREAM) * CM_PER_COL
    out = np.broadcast_to(hand, (ROWS, COLS)).astype(np.int16).copy()
    out[:, :4] = NODATA
    return out


def at(cm: int, lat: float = 12.89) -> tuple[float, float]:
    """(vĩ, kinh) phía đông sông có HAND = ``cm`` (bội của 2, tối đa 430)."""
    return lat, WEST + (STREAM + cm // CM_PER_COL + 0.5) * CELL


def write_package(folder: Path, hand: np.ndarray | None = None, **manifest: object) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    hand = grid() if hand is None else hand
    np.save(folder / "hand_cm.npy", hand, allow_pickle=False)
    transform = {
        "crs": "EPSG:4326",
        "west": WEST,
        "north": NORTH,
        "cell_deg": CELL,
        "rows": hand.shape[0],
        "cols": hand.shape[1],
        "nodata": NODATA,
    }
    (folder / "hand_transform.json").write_text(json.dumps(transform), encoding="utf-8")
    files = {
        n: hashlib.sha256((folder / n).read_bytes()).hexdigest()
        for n in ("hand_cm.npy", "hand_transform.json")
    }
    body = {
        "version": f"sb-20261231-{files['hand_cm.npy'][:8]}",
        "bbox": [WEST, NORTH - ROWS * CELL, WEST + COLS * CELL, NORTH],
        "source_id": "thu",
        "source_name": "Thung lũng thử",
        "source_release": "1",
        "licence": "public-domain",
        "attribution": "Nguồn: thung lũng dựng trong kiểm thử",
        "disclaimer": "",
        "resolution_m": 30,
        "vertical_error_cm": 150,
        "stream_threshold_km2": 5.0,
        "stage_step_cm": 10,
        "files": files,
        "built_at": "2026-12-31T00:00:00+00:00",
    }
    (folder / "manifest.json").write_text(json.dumps(body | manifest), encoding="utf-8")
    return folder
