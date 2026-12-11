"""Thời gian di chuyển cho bộ giải: bảng theo đường lưu sẵn, quay về ước lượng cho cặp điểm thiếu (F14 GĐ1, AC-F14-16).

Bảng ở ``data/reference/travel_time/travel_times.json``, dựng một lần ngoài sản phẩm bằng công cụ định tuyến mã mở trên
dữ liệu đường mở (T028, Vai D; công cụ, nguồn và giấy phép dữ liệu ghi ở ``data/reference/travel_time/README.md``).
Sản phẩm chỉ đọc bảng, không gọi dịch vụ định tuyến nào, nên chạy được OFFLINE.

Định dạng (đề xuất ở T024, Vai D sửa được ở T028):

- ``version``, ``source``, ``license``: ghi vào phương án và nhật ký;
- ``snap_m``: tọa độ cách một điểm của bảng không quá chừng này mét thì dùng điểm đó (mặc định 50);
- ``points``: danh sách ``{id, lat, lon}`` (căn cứ đội, điểm trong nhãn kịch bản);
- ``seconds``: theo phương tiện (``ca_no``, ``duong_bo``, ``di_bo``), ma trận vuông giây, hàng là điểm đi, cột là điểm đến,
  theo thứ tự ``points``. Phương tiện vắng mặt thì ước lượng.

Nhãn nguồn (``travel_time_source`` của phương án): ``bang-theo-duong:<version>`` khi mọi cặp dùng bảng; thêm
``+uoc-luong(<số cặp>)`` khi có cặp phải ước lượng; ``ESTIMATE_SOURCE`` khi không có bảng. Không bao giờ ghi "theo
đường" cho một số ước lượng (AC-F14-12).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from pydantic import Field, ValidationError, model_validator

from cuunan.domain.enums import TeamMode
from cuunan.domain.models import Strict
from cuunan.geo.coords import haversine_m

log = logging.getLogger(__name__)

DETOUR = 1.4
SPEED_KMH = {TeamMode.CA_NO: 12.0, TeamMode.DUONG_BO: 20.0, TeamMode.DI_BO: 3.5}
ESTIMATE_SOURCE = "uoc-luong-duong-chim-bay-x1.4"

Point = tuple[float, float]


def estimate_s(a: Point, b: Point, mode: TeamMode) -> int:
    """Ước lượng GĐ0: đường chim bay nhân hệ số đường vòng, chia tốc độ theo phương tiện."""
    km = haversine_m(a[0], a[1], b[0], b[1]) / 1000.0 * DETOUR
    return int(km / SPEED_KMH[mode] * 3600)


class RoadPoint(Strict):
    id: str = Field(min_length=1)
    lat: float
    lon: float


class RoadTable(Strict):
    version: str = Field(min_length=1)
    source: str = ""
    license: str = ""
    snap_m: float = Field(default=50.0, gt=0, le=500)
    points: list[RoadPoint] = Field(min_length=2)
    seconds: dict[TeamMode, list[list[int]]]

    @model_validator(mode="after")
    def _square(self) -> RoadTable:
        n = len(self.points)
        for mode, rows in self.seconds.items():
            if len(rows) != n or any(len(r) != n for r in rows):
                raise ValueError(f"bảng thời gian {mode.value} phải là ma trận {n}x{n} theo thứ tự points")
            if any(v < 0 for r in rows for v in r):
                raise ValueError(f"bảng thời gian {mode.value} có số giây âm")
        return self

    @property
    def label(self) -> str:
        return f"bang-theo-duong:{self.version}"

    def index_of(self, p: Point) -> int | None:
        best, best_m = None, self.snap_m
        for k, q in enumerate(self.points):
            d = haversine_m(p[0], p[1], q.lat, q.lon)
            if d <= best_m:
                best, best_m = k, d
        return best


class TravelTimes:
    """Thời gian giữa hai điểm cho một lần lập phương án; đếm số cặp phải ước lượng để ghi nhãn trung thực."""

    def __init__(self, road: RoadTable | None = None) -> None:
        self.road = road
        self._snap: dict[Point, int | None] = {}
        self.missing_points: set[Point] = set()  # điểm không khớp điểm nào của bảng
        self.missing_modes: set[TeamMode] = set()  # phương tiện bảng không có
        self.road_pairs = 0

    def _idx(self, p: Point) -> int | None:
        assert self.road is not None
        if p not in self._snap:
            self._snap[p] = self.road.index_of(p)
        return self._snap[p]

    def seconds(self, a: Point, b: Point, mode: TeamMode) -> int:
        if a == b:
            return 0
        if self.road is None:
            return estimate_s(a, b, mode)
        if mode not in self.road.seconds:
            self.missing_modes.add(mode)
            return estimate_s(a, b, mode)
        i, j = self._idx(a), self._idx(b)
        if i is None or j is None:
            self.missing_points.update(p for p, k in ((a, i), (b, j)) if k is None)
            return estimate_s(a, b, mode)
        self.road_pairs += 1
        return self.road.seconds[mode][i][j]

    def source(self) -> str:
        if self.road is None:
            return ESTIMATE_SOURCE
        parts = [f"{len(self.missing_points)} diem"] if self.missing_points else []
        parts += sorted(m.value for m in self.missing_modes)
        return self.road.label if not parts else f"{self.road.label}+uoc-luong({', '.join(parts)})"


def load_road_table(path: Path) -> RoadTable | None:
    """Bảng hợp lệ, hoặc ``None`` (ước lượng) khi chưa có hay hỏng; trường hợp hỏng có ghi log."""
    if not path.is_file():
        return None
    try:
        return RoadTable.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (ValueError, ValidationError):
        log.exception("bảng thời gian theo đường hỏng, dùng ước lượng: %s", path)
        return None


__all__ = ["ESTIMATE_SOURCE", "RoadTable", "TravelTimes", "estimate_s", "load_road_table"]
