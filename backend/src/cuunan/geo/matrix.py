"""Ma trận thời gian di chuyển cho solver điều động (cổng ``RoutingMatrix``).

* ``HaversineMatrix`` (mặc định, chạy OFFLINE): khoảng cách đường chim bay × hệ số đường vòng 1,4
  ÷ tốc độ theo phương tiện. Công thức chuyển nguyên từ ``dispatch/solver.py``, số y hệt.
* ``GoongMatrix`` (tùy chọn, có mạng): Goong Distance Matrix v2 CHỈ cho đội đường bộ (ca nô, đi bộ
  vẫn đường chim bay). Mỗi lượt gọi qua đủ cổng của ``GeoService`` (chế độ, hạn mức, ngắt mạch,
  POL-007 với ``has_coords=True``). Lỗi bất kỳ → cả phương tiện đó rơi về đường chim bay (tất định),
  lý do ghi trong ``closures_snapshot``. Cặp điểm Goong trả NOT_FOUND/ZERO_RESULTS → riêng cặp đó
  dùng đường chim bay, số cặp như vậy ghi trong ghi chú.
* ``PrefetchedMatrix``: kết quả ``GoongMatrix.prefetch`` lấy sẵn NGOÀI khóa kho; solver đọc trong
  khóa mà không gọi mạng.
* F23 T032 (AC-F23-14, FR-015): Goong không tránh vùng ngập. Lớp chặn có đa giác trong vùng hoạt động
  (``closures_block_online``) thì đội đường bộ không dùng Goong: ước lượng đường chim bay, không gọi mạng, nhãn
  nói lý do. Chỉ khi lớp chặn rỗng mới dùng Goong, và nhãn vẫn ghi "chưa tính vùng ngập".

Ma trận luôn vuông theo danh sách điểm ``points`` (đội trước, sự vụ sau). ``rows``/``cols`` cho biết
những ô solver THỰC SỰ dùng (đội cùng phương tiện + sự vụ → sự vụ): nguồn đắt tiền chỉ cần tính các ô
đó, ô còn lại điền ước lượng đường chim bay (VROOM không đọc vì xe không có điểm về).
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Protocol

from cuunan.domain.enums import TeamMode
from cuunan.geo.coords import haversine_m

if TYPE_CHECKING:
    from cuunan.domain.models import ClosureLayer
    from cuunan.geo.area import OperatingArea
    from cuunan.geo.service import GeoService, GeoUnavailableError

log = logging.getLogger(__name__)

Point = tuple[float, float]
Matrix = list[list[int]]
Key = tuple[float, float]  # tọa độ làm tròn COORD_DECIMALS chữ số (~11 m): khóa bộ đệm và điểm gửi đi
Pair = tuple[Key, Key]

SPEED_KMH = {TeamMode.CA_NO: 12.0, TeamMode.DUONG_BO: 20.0, TeamMode.DI_BO: 3.5}
DETOUR = 1.4
# Ghi chú ma trận khi solver chạy mặc định (không truyền ma trận): giữ nguyên chuỗi cũ từng byte
MATRIX_NOTE = "uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung ngap)"
FLOOD_NOTE = "chưa tính vùng ngập"
SEPARATOR = " · "

# Goong Distance Matrix v2: vehicle ∈ {car, bike, motorcycle, truck}. Chỉ đội đường bộ dùng Goong.
GOONG_VEHICLE = {TeamMode.DUONG_BO: "car"}
# Tài liệu Goong (help.goong.io, Distance Matrix V2, đọc 10/12/2026) KHÔNG công bố số điểm đầu/cuối
# tối đa mỗi lượt, nên chia khối 10 × 10 cho chắc.
CHUNK = 10
MAX_CALLS_PER_PLAN = 10  # trần lượt gọi ma trận cho MỘT lần đề xuất (trong trần ngày của GeoService)
MIN_INTERVAL_S = 0.25  # Goong giới hạn khoảng 5 lượt/giây: giãn các lượt gọi liên tiếp
COORD_DECIMALS = 4
# F23 T032: lý do ghi vào nhãn khi lớp chặn có vùng ngập, nên đội đường bộ không dùng Goong
CLOSURES_REASON = "lớp chặn có vùng ngập trong vùng hoạt động, Goong chưa tránh vùng ngập"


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


def closures_block_online(layer: ClosureLayer, area: OperatingArea) -> bool:
    """F23 T032 (AC-F23-14, FR-015): lớp chặn có đa giác giao vùng hoạt động thì đội đường bộ không được dùng nguồn
    thời gian trực tuyến, vì nguồn đó không tránh vùng ngập.

    Xét giao bằng khung bao của đa giác với khung địa bàn: thô nhưng chỉ sai theo hướng an toàn (đa giác sát biên
    ngoài tỉnh cũng chặn). Không có dữ liệu địa bàn thì không kiểm được, nên mọi đa giác đều chặn."""
    if not layer.polygons:
        return False
    if not area.boxes:
        return True
    for poly in layer.polygons:
        lons = [lon for ring in poly.rings for lon, _ in ring]
        lats = [lat for ring in poly.rings for _, lat in ring]
        lat0, lon0, lat1, lon1 = min(lats), min(lons), max(lats), max(lons)
        if any(lat0 <= b[2] and b[0] <= lat1 and lon0 <= b[3] and b[1] <= lon1 for b in area.boxes):
            return True
    return False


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


# ------------------------------------------------------------------ Goong (đội đường bộ)
def _key(p: Point) -> Key:
    return (round(p[0], COORD_DECIMALS), round(p[1], COORD_DECIMALS))


point_key = _key  # khóa tra ô của ``PrefetchedMatrix`` (bộ giải đọc từng cặp điểm, ``dispatch/solver.py``)


def _pair_query(vehicle: str, pair: Pair) -> str:
    (a, b), (c, d) = pair
    return f"{vehicle}|{a:.4f},{b:.4f}|{c:.4f},{d:.4f}"


def short_reason(err: GeoUnavailableError, allow_coords: bool) -> str:
    """Lý do ngắn cho ``closures_snapshot`` từ lỗi chặn của ``GeoService``."""
    if err.kind == "policy":
        if not allow_coords:
            return "POL-007 chặn gửi tọa độ ra ngoài (CUUNAN_GEO_ALLOW_COORDS_ONLINE=false)"
        return "POL-007 chặn"
    if err.kind in ("mode", "budget"):
        return err.reason_vi.split(": ", 1)[0]
    return err.reason_vi


@dataclass(frozen=True, slots=True)
class MatrixRequest:
    """Bài toán chụp dưới khóa kho: điểm (đội trước, sự vụ sau) và ô cần theo từng phương tiện."""

    points: tuple[Point, ...]
    needs: dict[TeamMode, tuple[list[int], list[int]]]


@dataclass(slots=True)
class ModeResult:
    """Kết quả một phương tiện. ``table=None`` nghĩa là cả phương tiện dùng đường chim bay."""

    matrix: Matrix
    note: str
    table: dict[Pair, int | None] | None = None  # None trong ô = Goong không tìm được đường
    live_calls: int = 0
    live_pairs: int = 0
    cached_pairs: int = 0
    estimated_pairs: int = 0


@dataclass(slots=True)
class PrefetchedMatrix:
    """Ma trận đã lấy sẵn. ``durations_s`` không bao giờ gọi mạng (dùng được trong khóa kho).

    Tra từng ô theo cặp tọa độ đã làm tròn, nên sự vụ đổi thứ tự hoặc bớt đi giữa lúc lấy và lúc giải
    vẫn dùng được. Thiếu dù một ô cần thiết (sự vụ mới xuất hiện) thì cả phương tiện rơi về đường chim
    bay và ghi lý do.
    """

    results: dict[TeamMode, ModeResult] = field(default_factory=dict)
    provider: str = "goong"

    def durations_s(
        self,
        points: Sequence[Point],
        mode: TeamMode,
        *,
        rows: Sequence[int] | None = None,
        cols: Sequence[int] | None = None,
    ) -> tuple[Matrix, str]:
        base = HaversineMatrix().durations_s(points, mode)[0]
        res = self.results.get(mode)
        if res is None:
            return base, haversine_note(mode)
        if res.table is None:
            return base, res.note
        keys = [_key(p) for p in points]
        out = [list(r) for r in base]
        for i in rows if rows is not None else range(len(points)):
            for j in cols if cols is not None else range(len(points)):
                if keys[i] == keys[j]:
                    continue
                if (keys[i], keys[j]) not in res.table:
                    return base, fallback_note(mode, "danh sách điểm đổi trong lúc lấy ma trận")
                value = res.table[(keys[i], keys[j])]
                if value is not None:
                    out[i][j] = value
        return out, res.note

    def summary(self) -> dict[str, Any]:
        """Tóm tắt cho nhật ký quyết định: chỉ số đếm, không có tọa độ."""
        return {
            "provider": self.provider,
            "live_calls": sum(r.live_calls for r in self.results.values()),
            "live_pairs": sum(r.live_pairs for r in self.results.values()),
            "cached_pairs": sum(r.cached_pairs for r in self.results.values()),
            "estimated_pairs": sum(r.estimated_pairs for r in self.results.values()),
            "fallback_modes": [  # phương tiện lẽ ra dùng Goong nhưng đã rơi về đường chim bay
                m.value for m in GOONG_VEHICLE if m in self.results and self.results[m].table is None
            ],
        }


class GoongMatrix:
    """Goong Distance Matrix v2 cho đội đường bộ, bộ đệm từng cặp điểm, rơi về đường chim bay khi lỗi.

    ``durations_s`` CÓ THỂ gọi mạng: trong ``CommandCenter`` chỉ gọi qua ``prefetch`` ở NGOÀI khóa kho.
    Điểm gửi đi và khóa bộ đệm đều là tọa độ làm tròn 4 chữ số thập phân (~11 m).
    """

    provider = "goong"

    def __init__(
        self,
        geo: GeoService,
        *,
        chunk: int = CHUNK,
        max_calls: int = MAX_CALLS_PER_PLAN,
        min_interval_s: float = MIN_INTERVAL_S,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._geo = geo
        self._chunk = max(1, chunk)
        self._max_calls = max(0, max_calls)
        self._min_interval_s = max(0.0, min_interval_s)
        self._sleep = sleep
        self._last_call: float | None = None
        self._pace_lock = threading.Lock()  # nhiều lần đề xuất song song vẫn giãn lượt gọi

    def durations_s(
        self,
        points: Sequence[Point],
        mode: TeamMode,
        *,
        rows: Sequence[int] | None = None,
        cols: Sequence[int] | None = None,
    ) -> tuple[Matrix, str]:
        res = self.compute(points, mode, rows=rows, cols=cols)
        return res.matrix, res.note

    def prefetch(self, req: MatrixRequest, *, blocked_reason: str | None = None) -> PrefetchedMatrix:
        """Lấy sẵn mọi phương tiện của bài toán (gọi NGOÀI khóa kho). Không bao giờ ném lỗi.

        ``blocked_reason`` (F23 T032): có lý do thì phương tiện dùng Goong rơi về đường chim bay ngay, không gọi mạng,
        và nhãn ghi lý do đó; bên gọi đặt khi ``closures_block_online``."""
        results: dict[TeamMode, ModeResult] = {}
        for mode, (rows, cols) in req.needs.items():
            if blocked_reason is not None and mode in GOONG_VEHICLE:
                log.info("ma trận %s dùng đường chim bay: %s", mode.value, blocked_reason)
                base = HaversineMatrix().durations_s(req.points, mode)[0]
                results[mode] = ModeResult(base, fallback_note(mode, blocked_reason))
                continue
            try:
                results[mode] = self.compute(req.points, mode, rows=rows, cols=cols)
            except Exception:  # lỗi bất ngờ: phương tiện này dùng đường chim bay, kế hoạch vẫn ra
                log.exception("lấy ma trận %s lỗi, dùng đường chim bay", mode.value)
                base = HaversineMatrix().durations_s(req.points, mode)[0]
                results[mode] = ModeResult(base, fallback_note(mode, "nguồn ma trận lỗi"))
        return PrefetchedMatrix(results)

    def _pace(self) -> None:
        with self._pace_lock:
            if self._last_call is not None and self._min_interval_s > 0:
                wait = self._min_interval_s - (time.monotonic() - self._last_call)
                if wait > 0:
                    self._sleep(wait)
            self._last_call = time.monotonic()

    def compute(
        self,
        points: Sequence[Point],
        mode: TeamMode,
        *,
        rows: Sequence[int] | None = None,
        cols: Sequence[int] | None = None,
    ) -> ModeResult:
        from cuunan.geo.service import GeoUnavailableError

        base = HaversineMatrix().durations_s(points, mode)[0]
        vehicle = GOONG_VEHICLE.get(mode)
        if vehicle is None:
            return ModeResult(base, haversine_note(mode))

        def fallback(reason: str, **counts: int) -> ModeResult:
            log.info("ma trận %s dùng đường chim bay: %s", mode.value, reason)
            return ModeResult(base, fallback_note(mode, reason), None, **counts)

        ok, reason = self._geo.configured()
        if not ok:
            return fallback(reason.split(": ", 1)[0])
        keys = [_key(p) for p in points]
        row_ix = list(rows) if rows is not None else list(range(len(points)))
        col_ix = list(cols) if cols is not None else list(range(len(points)))
        pairs = sorted({(keys[i], keys[j]) for i in row_ix for j in col_ix if keys[i] != keys[j]})
        if not pairs:
            return ModeResult(base, haversine_note(mode), {})

        table: dict[Pair, int | None] = {}
        for pair in pairs:
            hit = self._geo.matrix_cache_get(_pair_query(vehicle, pair))
            if isinstance(hit, dict) and "s" in hit:
                s = hit["s"]
                table[pair] = int(s) if isinstance(s, int | float) and s >= 0 else None
        cached = len(table)
        missing = {p for p in pairs if p not in table}
        calls = live_pairs = 0
        if missing:
            origins = sorted({a for a, _ in missing})
            dests = sorted({b for _, b in missing})
            blocks = [
                (origins[i : i + self._chunk], dests[j : j + self._chunk])
                for i in range(0, len(origins), self._chunk)
                for j in range(0, len(dests), self._chunk)
            ]
            blocks = [(o, d) for o, d in blocks if any((a, b) in missing for a in o for b in d)]
            allowed = min(self._max_calls, self._geo.calls_left())
            if len(blocks) > allowed:
                return fallback(
                    f"cần {len(blocks)} lượt gọi ma trận, chỉ được dùng {allowed}", cached_pairs=cached
                )
            fresh: dict[str, Any] = {}
            try:
                for o, d in blocks:
                    self._pace()
                    cells = self._geo.distance_matrix(list(o), list(d), vehicle)
                    calls += 1
                    for a, row in zip(o, cells, strict=True):
                        for b, cell in zip(d, row, strict=True):
                            if a == b:
                                continue
                            value = cell[1] if cell is not None and cell[1] >= 0 else None
                            fresh[_pair_query(vehicle, (a, b))] = {"s": value}
                            if (a, b) in missing and (a, b) not in table:
                                table[(a, b)] = value
                                live_pairs += 1
            except GeoUnavailableError as err:
                return fallback(
                    short_reason(err, self._geo.allow_coords), live_calls=calls, cached_pairs=cached
                )
            finally:
                self._geo.matrix_cache_put(fresh)  # giữ cả phần đã lấy được trước khi lỗi
            if len(table) < len(pairs):  # Goong trả thiếu ô (không nên xảy ra): không đoán
                return fallback("Goong trả thiếu ô ma trận", live_calls=calls, cached_pairs=cached)

        out = [list(r) for r in base]
        estimated: set[Pair] = set()
        for i in row_ix:
            for j in col_ix:
                if keys[i] == keys[j]:
                    continue
                value = table[(keys[i], keys[j])]
                if value is None:
                    estimated.add((keys[i], keys[j]))
                else:
                    out[i][j] = value
        origin_vi = "live + cached" if calls and cached else ("live" if calls else "cached")
        note = f"Goong {vehicle} ({origin_vi})"
        if estimated:
            note += f", {len(estimated)}/{len(pairs)} cặp không có đường, ước lượng đường chim bay"
        return ModeResult(out, note, table, calls, live_pairs, cached, len(estimated))
