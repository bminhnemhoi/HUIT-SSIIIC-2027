"""Mực nền: "0 cm" của thanh trượt khớp với lớp vùng ngập hiện hành (F40 T018, research.md R-04)."""

from __future__ import annotations

from datetime import datetime

import numpy as np
import shapely

from cuunan.geo.coords import FloodLayer, Polygons
from cuunan.sandbox.dataset import NODATA, SandboxData
from cuunan.sandbox.engine import BASELINE_MAX_CM, M_PER_DEG, bins
from cuunan.sandbox.models import FIT_THRESHOLD, STEP_CM, StageBaseline

WINDOW_M = 2_000.0  # [Mục tiêu] chỉ so quanh vùng ngập: bãi sông ở xa không kéo chỉ số về 0


def _shape(polygons: Polygons) -> shapely.Geometry:
    parts = [shapely.Polygon(p[0], p[1:]) for p in polygons if p]
    return shapely.union_all([shapely.make_valid(g) for g in parts])


def fit_baseline(data: SandboxData, flood: FloodLayer, now: datetime) -> StageBaseline:
    """Mực trong 0–1.500 cm cho chỉ số trùng khớp (giao chia hợp) lớn nhất; hòa thì lấy mực thấp hơn.

    Chỉ số bằng 0 hoặc lớn nhất ngay ở mép thang nghĩa là không mực nào giống lớp ngập (ví dụ vùng minh họa vẽ quanh tâm xã,
    trùm cả đồi). Lấy mép thang làm "mực hiện tại" thì thanh trượt bắt đầu ở 15 m, nên trường hợp này là chưa hiệu chỉnh: 0 cm
    là mực lòng sông, vẫn ghi phiên bản lớp và chỉ số để màn hình nói được vì sao."""
    none = StageBaseline(stage_abs_cm=0, source="chua_hieu_chinh", trusted=False, computed_at=now)
    if not flood.zones:
        return none
    wet = _shape(tuple(p for z in flood.zones for p in z.polygons))
    window = shapely.buffer(wet, WINDOW_M / M_PER_DEG)
    if flood.coverage:  # ngoài vùng quan sát thì lớp ngập không nói gì, nên không tính là "không ngập"
        window = shapely.intersection(window, _shape(flood.coverage))
    rows, cols = data.span(*window.bounds) if not window.is_empty else (slice(0, 0), slice(0, 0))
    hand = np.asarray(data.hand[rows, cols])
    if hand.size == 0:
        return none
    lat, lon = data.centres(rows, cols)
    xs, ys = np.meshgrid(lon, lat)
    seen = (hand != NODATA) & shapely.contains_xy(window, xs, ys)
    inside = seen & shapely.contains_xy(wet, xs, ys)
    total = int(np.count_nonzero(inside))
    if total == 0:
        return none
    count = BASELINE_MAX_CM // STEP_CM + 1
    hit = np.cumsum(bins(hand[inside], count))
    extra = np.cumsum(bins(hand[seen & ~inside], count))
    iou = hit / (total + extra)
    best = int(np.argmax(iou))
    fit = round(float(iou[best]), 3)
    if fit == 0 or best == count - 1:
        return none.model_copy(update={"flood_layer_version": flood.version, "fit_iou": fit})
    return StageBaseline(
        stage_abs_cm=best * STEP_CM,
        source="lop_ngap",
        flood_layer_version=flood.version,
        fit_iou=fit,
        trusted=fit >= FIT_THRESHOLD,
        computed_at=now,
    )
