"""Bộ tính của sa bàn (F40 T017, T032). Một quy tắc duy nhất: một điểm ngập ở mực s khi HAND ≤ s.

Quy tắc là một phép so sánh nên tập nhà ngập ở mực thấp luôn nằm trong tập ở mực cao (SC-002). Trình duyệt dùng cùng quy tắc
trên cùng các đường cong; ``web/e2e/sandbox.spec.ts`` so hai bên.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from cuunan.domain.households import REVIEW_STATES, Household, HouseholdState
from cuunan.geo.grid import DLAT, DLON, Cell
from cuunan.sandbox.dataset import NODATA, SandboxData
from cuunan.sandbox.models import (
    DELTA_MAX_CM,
    ROOF_RISK_DEPTH_CM,
    STEP_CM,
    Band,
    FloodStageResult,
    Method,
    StageBaseline,
)

BASELINE_MAX_CM = 1500
M_PER_DEG = 111_320.0


@dataclass(frozen=True)
class LocatedHome:
    """Một hộ của sổ F38 kèm HAND tại vị trí của hộ và trạng thái đọc lúc tính."""

    household: Household
    hand_cm: int | None
    method: Method
    state: HouseholdState

    @property
    def vulnerable(self) -> bool:
        return bool(self.household.vulnerable) or self.household.cannot_self_move


def locate(data: SandboxData, home: Household, state: HouseholdState) -> LocatedHome:
    if home.lat is None or home.lon is None:
        return LocatedHome(home, None, "thieu_du_lieu", state)
    at = data.index(home.lat, home.lon)
    if at is None:
        return LocatedHome(home, None, "ngoai_khu_vuc", state)
    hand = int(data.hand[at])
    if hand == NODATA:
        return LocatedHome(home, None, "thieu_du_lieu", state)
    return LocatedHome(home, hand, "nha" if home.location_resolution == "nha" else "tam_thon", state)


def depth_class(depth_cm: int) -> str:
    """Lớp độ sâu, cùng tên với ``depth_class`` của lớp vùng ngập. Giao diện chỉ hiện lớp, không hiện số (FR-006)."""
    for limit, name in ((50, "duoi_0_5m"), (100, "0_5_1m"), (200, "1_2m")):
        if depth_cm < limit:
            return name
    return "tren_2m"


def bins(hand: np.ndarray, count: int) -> np.ndarray:
    """Số ô theo bước: phần tử k đếm các ô có mực nhỏ nhất làm ngập là k × 10 cm. Bỏ ô trống và ô cao hơn thang."""
    ok = hand[(hand >= 0) & (hand <= (count - 1) * STEP_CM)]
    return np.bincount((ok.astype(np.int32) + STEP_CM - 1) // STEP_CM, minlength=count)


@dataclass(frozen=True)
class Curves:
    """Diện tích và số nóc nhà theo bước 10 cm, tính một lần cho một gói dữ liệu và một lớp số nhà."""

    area_km2: list[float]
    roofs_est: list[float]

    @classmethod
    def compute(cls, data: SandboxData, buildings: Mapping[Cell, int]) -> Curves:
        count = (BASELINE_MAX_CM + DELTA_MAX_CM + data.dataset.vertical_error_cm) // STEP_CM + 1
        rows, cols = data.hand.shape
        lat, _ = data.centres(slice(0, rows), slice(0, cols))
        row_km2 = (data.cell_deg * M_PER_DEG / 1000) ** 2 * np.cos(np.radians(lat))
        area = np.zeros(count)
        for r in range(rows):
            area += bins(data.hand[r], count) * row_km2[r]
        roofs = np.zeros(count)
        for (i, j), n in buildings.items():  # nhà coi như phân bố đều trên phần ô có dữ liệu độ cao (R-07)
            rs, cs = data.span(j * DLON, i * DLAT, (j + 1) * DLON, (i + 1) * DLAT)
            cell = data.hand[rs, cs]
            if known := int(np.count_nonzero(cell != NODATA)):
                roofs += bins(cell, count) * (n / known)
        return cls(
            [round(float(v), 3) for v in np.cumsum(area)], [round(float(v), 1) for v in np.cumsum(roofs)]
        )


def _floor_step(value: int) -> int:
    return max(0, value) // STEP_CM * STEP_CM


def stage_result(
    data: SandboxData, curves: Curves, baseline: StageBaseline, homes: Sequence[LocatedHome], delta_cm: int
) -> FloodStageResult:
    """Kết quả ở mực nền + ``delta_cm``: giá trị giữa và khoảng theo sai số độ cao."""
    stage = _floor_step(baseline.stage_abs_cm + delta_cm)
    error = data.dataset.vertical_error_cm
    levels = (_floor_step(stage - error), stage, _floor_step(stage + error))

    def band(value: Callable[[int], int | float]) -> Band:
        low, mid, high = (value(s) for s in levels)
        return Band(low=low, mid=mid, high=high)

    placed = [(h, h.hand_cm) for h in homes if h.hand_cm is not None]

    def count(keep: Callable[[LocatedHome, int], bool]) -> Band | None:
        """Số hộ ngập (``keep`` nhận hộ và độ sâu ước tính); chưa có sổ hộ thì ``None``, không phải 0."""
        if not homes:
            return None
        return band(lambda s: sum(1 for h, hand in placed if hand <= s and keep(h, s - hand)))

    return FloodStageResult(
        stage_abs_cm=stage,
        delta_cm=stage - baseline.stage_abs_cm,
        area_km2=band(lambda s: curves.area_km2[s // STEP_CM]),
        roofs_est=band(lambda s: curves.roofs_est[s // STEP_CM]),
        households=count(lambda h, depth: True),
        vulnerable_households=count(lambda h, depth: h.vulnerable),
        roof_risk_houses=count(lambda h, depth: h.household.single_storey and depth >= ROOF_RISK_DEPTH_CM),
        unknown_households=(
            sum(1 for h, hand in placed if hand <= stage and h.state in REVIEW_STATES) if homes else None
        ),
        outside_model=len(homes) - len(placed),
        dataset_version=data.dataset.version,
        baseline=baseline,
    )
