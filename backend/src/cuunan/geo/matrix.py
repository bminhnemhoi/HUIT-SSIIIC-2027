"""Ma trận thời gian di chuyển cho solver điều động (cổng ``RoutingMatrix``).

* ``HaversineMatrix`` (mặc định, chạy OFFLINE): khoảng cách đường chim bay × hệ số đường vòng 1,4
  ÷ tốc độ theo phương tiện. Công thức chuyển nguyên từ ``dispatch/solver.py``, số y hệt.

Ma trận luôn vuông theo danh sách điểm ``points`` (đội trước, sự vụ sau). ``rows``/``cols`` cho biết
những ô solver THỰC SỰ dùng (đội cùng phương tiện + sự vụ → sự vụ): nguồn đắt tiền chỉ cần tính các ô
đó, ô còn lại điền ước lượng đường chim bay (VROOM không đọc vì xe không có điểm về).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from cuunan.domain.enums import TeamMode
from cuunan.geo.coords import haversine_m

Point = tuple[float, float]
Matrix = list[list[int]]

SPEED_KMH = {TeamMode.CA_NO: 12.0, TeamMode.DUONG_BO: 20.0, TeamMode.DI_BO: 3.5}
DETOUR = 1.4
# Ghi chú ma trận khi solver chạy mặc định (không truyền ma trận): giữ nguyên chuỗi cũ từng byte
MATRIX_NOTE = "uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung ngap)"
FLOOD_NOTE = "chưa tính vùng ngập"
SEPARATOR = " · "


def travel_s(a: Point, b: Point, mode: TeamMode) -> int:
    km = haversine_m(a[0], a[1], b[0], b[1]) / 1000.0 * DETOUR
    return int(km / SPEED_KMH[mode] * 3600)


def haversine_note(mode: TeamMode) -> str:
    speed = f"{SPEED_KMH[mode]:g}".replace(".", ",")
    return f"ước lượng đường chim bay ×1,4 ở {speed} km/h"


def fallback_note(mode: TeamMode, reason: str) -> str:
    return f"{haversine_note(mode)} (không dùng Goong: {reason})"


def closures_text(notes: dict[TeamMode, str]) -> str:
    """Chuỗi ``closures_snapshot`` đọc được theo từng phương tiện, thứ tự cố định theo ``TeamMode``.

    Ví dụ: ``duong_bo: Goong car (live) · ca_no: ước lượng đường chim bay ×1,4 ở 12 km/h · chưa tính
    vùng ngập``. Khóa phương tiện là mã ASCII; tách được bằng ``" · "`` rồi ``": "``.
    """
    parts = [f"{m.value}: {notes[m]}" for m in TeamMode if m in notes]
    return SEPARATOR.join([*parts, FLOOD_NOTE])


def matrix_needs(modes: Sequence[TeamMode], n_jobs: int) -> dict[TeamMode, tuple[list[int], list[int]]]:
    """Các ô solver dùng, theo phương tiện: hàng = đội của phương tiện đó + mọi sự vụ, cột = mọi sự vụ.

    ``modes[k]`` là phương tiện của đội thứ k (điểm k); sự vụ là các điểm ``len(modes)…``.
    """
    jobs = list(range(len(modes), len(modes) + n_jobs))
    return {
        mode: ([k for k, m in enumerate(modes) if m == mode] + jobs, jobs)
        for mode in TeamMode
        if mode in modes
    }


class RoutingMatrix(Protocol):
    """Nguồn ma trận thời gian (giây) giữa các điểm cho một loại phương tiện.

    Trả ``(ma trận vuông len(points)×len(points), ghi chú nguồn)``. Không được ném lỗi vì mạng/hạn
    mức: nguồn ngoài lỗi thì tự rơi về đường chim bay và nói lý do trong ghi chú.
    """

    def durations_s(
        self,
        points: Sequence[Point],
        mode: TeamMode,
        *,
        rows: Sequence[int] | None = None,
        cols: Sequence[int] | None = None,
    ) -> tuple[Matrix, str]: ...


class HaversineMatrix:
    """Ước lượng đường chim bay; không gọi mạng, tất định."""

    provider = "haversine"

    def durations_s(
        self,
        points: Sequence[Point],
        mode: TeamMode,
        *,
        rows: Sequence[int] | None = None,
        cols: Sequence[int] | None = None,
    ) -> tuple[Matrix, str]:
        return [[travel_s(a, b, mode) for b in points] for a in points], haversine_note(mode)
