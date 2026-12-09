"""Ma trận Goong cho đội đường bộ: đọc rows/elements, chia khối, bộ đệm từng cặp, rơi về đường chim bay.

Không gọi mạng thật: máy chủ Goong giả qua ``httpx.MockTransport``, khóa giả.
"""

from __future__ import annotations

from datetime import UTC, datetime

import httpx
import pytest
from pydantic import SecretStr

from cuunan.config import OperatingMode
from cuunan.dispatch import plan_dispatch
from cuunan.domain.enums import LocationResolution, Priority, TeamMode
from cuunan.domain.models import Incident, Location, Team, TriageDecision
from cuunan.geo import AdminResolver
from cuunan.geo.matrix import (
    GoongMatrix,
    HaversineMatrix,
    MatrixRequest,
    PrefetchedMatrix,
    matrix_needs,
    travel_s,
)
from cuunan.geo.service import GeoService
from cuunan.ledger import DecisionLedger
from cuunan.policy import PolicyEngine
from tests.goong_fixtures import FAKE_KEY, forbid_network, json_response

# Hai căn cứ đội đường bộ + 12 điểm sự vụ tổng hợp trong vùng Tây Hòa / Phú Hòa (Đắk Lắk)
TEAMS = [(13.0799, 109.289), (13.1366, 109.252)]
JOBS = [(round(12.88 + 0.011 * k, 4), round(109.20 + 0.007 * k, 4)) for k in range(12)]
POINTS = TEAMS + JOBS


def fake_duration(a: tuple[float, float], b: tuple[float, float]) -> int:
    """Thời gian "đường thật" giả: tất định, khác hẳn ước lượng đường chim bay."""
    return 60 + int(abs(a[0] - b[0]) * 50_000 + abs(a[1] - b[1]) * 50_000)


def _parse(raw: str) -> list[tuple[float, float]]:
    return [(float(x), float(y)) for x, y in (p.split(",") for p in raw.split("|"))]


class MatrixServer:
    """Máy chủ Distance Matrix giả: tính ô theo ``fake_duration``, ghi lại kích thước từng yêu cầu."""

    def __init__(self, *, not_found: set[tuple[tuple[float, float], tuple[float, float]]] | None = None):
        self.requests: list[httpx.Request] = []
        self.sizes: list[tuple[int, int]] = []
        self.not_found = not_found or set()
        self.fail_from: int | None = None  # từ yêu cầu thứ n (0-based) trả HTTP 500
        self.remaining = 990

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert request.url.path == "/v2/distancematrix"
        q = request.url.params
        assert q["api_key"] == FAKE_KEY
        assert q["vehicle"] == "car"
        if self.fail_from is not None and len(self.requests) > self.fail_from:
            return json_response({"error": {"code": "INTERNAL"}}, 500)
        origins, dests = _parse(q["origins"]), _parse(q["destinations"])
        self.sizes.append((len(origins), len(dests)))
        self.remaining -= 1
        rows = []
        for a in origins:
            elements = []
            for b in dests:
                if (a, b) in self.not_found:
                    elements.append({"status": "NOT_FOUND"})
                else:
                    d = fake_duration(a, b)
                    elements.append({"distance": {"value": d * 10}, "duration": {"value": d}, "status": "OK"})
            rows.append({"elements": elements})
        return json_response({"rows": rows}, remaining=self.remaining)

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self)


@pytest.fixture(scope="module")
def resolver() -> AdminResolver:
    return AdminResolver(["Đắk Lắk"], area_hint=["Phú Yên"])


@pytest.fixture
def make_geo(settings, resolver):
    def _make(handler=forbid_network, *, ledger=None, **overrides) -> GeoService:
        cfg = {
            "mode": OperatingMode.ONLINE,
            "geo_provider": "goong",
            "goong_api_key": SecretStr(FAKE_KEY),
            "goong_base_url": "https://goong.test",
            "geo_allow_coords_online": True,
            "routing_provider": "goong",
            **overrides,
        }
        s = settings.model_copy(update=cfg)
        return GeoService(
            s,
            PolicyEngine(ledger),
            resolver,
            transport=httpx.MockTransport(handler),
            clock=lambda: datetime(2026, 12, 10, 3, 0, tzinfo=UTC),
        )

    return _make


def road_needs() -> tuple[list[int], list[int]]:
    return matrix_needs([TeamMode.DUONG_BO, TeamMode.DUONG_BO], len(JOBS))[TeamMode.DUONG_BO]


def compute(geo: GeoService, points=POINTS, mode=TeamMode.DUONG_BO, **kw):
    rows, cols = matrix_needs([TeamMode.DUONG_BO] * len(TEAMS), len(points) - len(TEAMS))[TeamMode.DUONG_BO]
    return GoongMatrix(geo, min_interval_s=0, **kw).compute(points, mode, rows=rows, cols=cols)


# ------------------------------------------------------------------ đọc và chia khối
def test_parses_rows_elements_and_chunks_at_ten_by_ten(make_geo):
    server = MatrixServer()
    geo = make_geo(server)
    res = compute(geo)
    # 14 điểm đầu (2 đội + 12 sự vụ) × 12 điểm cuối → khối 10×10: 2 × 2 = 4 lượt
    assert len(server.requests) == 4
    assert all(o <= 10 and d <= 10 for o, d in server.sizes)
    assert res.note == "Goong car (live)"
    assert res.live_calls == 4
    rows, cols = road_needs()
    for i in rows:
        for j in cols:
            if i != j:
                assert res.matrix[i][j] == fake_duration(POINTS[i], POINTS[j])
    # ô solver không đọc (sự vụ → căn cứ đội) vẫn là đường chim bay, không tốn lượt gọi
    assert res.matrix[2][0] == travel_s(POINTS[2], POINTS[0], TeamMode.DUONG_BO)
    assert all(res.matrix[i][i] == 0 for i in range(len(POINTS)))
    assert geo.status().calls_today == 4


def test_sends_rounded_coordinates_only(make_geo):
    server = MatrixServer()
    geo = make_geo(server)
    points = [(13.07991234, 109.28912345), (12.8812345, 109.2012345), (12.9056789, 109.2398765)]
    rows, cols = matrix_needs([TeamMode.DUONG_BO], 2)[TeamMode.DUONG_BO]
    GoongMatrix(geo, min_interval_s=0).compute(points, TeamMode.DUONG_BO, rows=rows, cols=cols)
    sent = _parse(server.requests[0].url.params["origins"])
    for lat, lon in sent:
        assert (lat, lon) == (round(lat, 4), round(lon, 4))  # ~11 m, không gửi đủ độ chính xác


def test_boat_and_foot_teams_never_call_goong(make_geo):
    geo = make_geo(forbid_network)
    for mode in (TeamMode.CA_NO, TeamMode.DI_BO):
        matrix, note = GoongMatrix(geo, min_interval_s=0).durations_s(POINTS, mode)
        assert matrix == HaversineMatrix().durations_s(POINTS, mode)[0]
        assert note.startswith("ước lượng đường chim bay ×1,4")
    assert geo.client_constructed is False


def test_not_found_pair_uses_haversine_for_that_pair_only(make_geo):
    server = MatrixServer(not_found={(POINTS[0], POINTS[5])})  # Goong không tìm được đường cho cặp này
    geo = make_geo(server)
    res = compute(geo)
    assert res.matrix[0][5] == travel_s(POINTS[0], POINTS[5], TeamMode.DUONG_BO)
    assert res.matrix[0][6] == fake_duration(POINTS[0], POINTS[6])
    assert res.estimated_pairs == 1
    assert res.note.startswith("Goong car (live), 1/")
    assert "cặp không có đường, ước lượng đường chim bay" in res.note


# ------------------------------------------------------------------ bộ đệm từng cặp
def test_second_run_is_served_from_the_per_pair_cache(make_geo):
    server = MatrixServer()
    geo = make_geo(server)
    compute(geo)
    first = len(server.requests)
    again = compute(geo)
    assert len(server.requests) == first  # không gọi thêm
    assert again.note == "Goong car (cached)"
    assert again.cached_pairs > 0
    assert again.live_calls == 0
    assert geo.status().metrics["matrix_cache_pairs"] == again.cached_pairs

    # thêm một sự vụ mới: chỉ hỏi các cặp còn thiếu, ghi chú nói rõ live + cached
    extra = (12.95, 109.30)
    res = compute(geo, points=[*POINTS, extra])
    assert res.note == "Goong car (live + cached)"
    new = server.requests[first:]
    assert new
    assert all(str(extra[0]) in r.url.params["origins"] + r.url.params["destinations"] for r in new)


def test_cache_file_holds_no_key_and_no_raw_coordinates(make_geo, settings):
    geo = make_geo(MatrixServer())
    compute(geo)
    raw = settings.geo_cache_file.read_text(encoding="utf-8")
    assert FAKE_KEY not in raw
    assert "109.2" not in raw  # khóa bộ đệm là băm sha256, giá trị chỉ là số giây
    assert '"s":' in raw.replace(" ", "")


# ------------------------------------------------------------------ rơi về đường chim bay
def test_budget_too_small_falls_back_for_the_mode_without_calling(make_geo):
    geo = make_geo(forbid_network, geo_daily_limit=3)
    res = compute(geo)
    assert res.table is None
    assert res.matrix == HaversineMatrix().durations_s(POINTS, TeamMode.DUONG_BO)[0]
    assert "cần 4 lượt gọi ma trận, chỉ được dùng 3" in res.note
    assert "không dùng Goong" in res.note


def test_per_plan_cap_limits_calls(make_geo):
    geo = make_geo(forbid_network)
    res = compute(geo, max_calls=2)
    assert res.table is None
    assert "chỉ được dùng 2" in res.note


def test_error_mid_way_falls_back_and_keeps_partial_cache(make_geo):
    server = MatrixServer()
    server.fail_from = 1  # lượt đầu thành công, lượt thứ hai HTTP 500
    geo = make_geo(server)
    res = compute(geo)
    assert res.table is None
    assert res.matrix == HaversineMatrix().durations_s(POINTS, TeamMode.DUONG_BO)[0]
    assert "không dùng Goong: Goong trả lỗi HTTP 500" in res.note
    assert FAKE_KEY not in res.note
    assert "goong.test" not in res.note
    server.fail_from = None
    before = len(server.requests)
    ok = compute(geo)
    assert ok.note == "Goong car (live + cached)"  # khối đã lấy được trước lỗi nằm trong bộ đệm
    assert len(server.requests) - before == 3


def test_open_breaker_falls_back_without_calling(make_geo):
    server = MatrixServer()
    server.fail_from = 0
    geo = make_geo(server)
    for _ in range(3):  # 3 lỗi liên tiếp → ngắt mạch
        assert compute(geo).table is None
    sent = len(server.requests)
    res = compute(geo)
    assert len(server.requests) == sent
    assert "Tạm ngừng gọi Goong" in res.note
    assert geo.status().breaker_open_until is not None


def test_pol_007_blocks_when_coordinates_not_allowed(make_geo):
    ledger = DecisionLedger()
    geo = make_geo(forbid_network, ledger=ledger, geo_allow_coords_online=False)
    res = compute(geo)
    assert res.table is None
    assert "POL-007 chặn gửi tọa độ ra ngoài" in res.note
    assert res.matrix == HaversineMatrix().durations_s(POINTS, TeamMode.DUONG_BO)[0]
    rows = [e for e in ledger if e.action == "POLICY:CHAN"]
    assert len(rows) == 1
    assert rows[0].payload["requested"] == "GOI_DICH_VU_BAN_DO"
    assert "109.2" not in rows[0].model_dump_json()  # nhật ký không chép tọa độ
    assert geo.client_constructed is False


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"mode": OperatingMode.OFFLINE}, "Chế độ OFFLINE"),
        ({"mode": OperatingMode.DEGRADED}, "Chế độ DEGRADED"),
        ({"goong_api_key": None}, "Chưa đặt khóa Goong (CUUNAN_GOONG_API_KEY)"),
        ({"geo_provider": "none"}, "Chưa bật dịch vụ bản đồ trực tuyến"),
    ],
)
def test_inactive_geo_never_builds_a_client(make_geo, overrides, reason):
    geo = make_geo(forbid_network, **overrides)
    res = compute(geo)
    assert res.table is None
    assert res.note.endswith(f"(không dùng Goong: {reason})")
    assert geo.client_constructed is False


def test_calls_are_paced_for_goong_rate_limit(make_geo):
    waits: list[float] = []
    geo = make_geo(MatrixServer())
    rows, cols = road_needs()
    GoongMatrix(geo, min_interval_s=0.25, sleep=waits.append).compute(
        POINTS, TeamMode.DUONG_BO, rows=rows, cols=cols
    )
    assert len(waits) == 3  # 4 lượt → 3 lần chờ giữa các lượt
    assert all(0 < w <= 0.25 for w in waits)


# ------------------------------------------------------------------ lấy sẵn ngoài khóa, giải trong khóa
def _req(points=POINTS) -> MatrixRequest:
    modes = [TeamMode.DUONG_BO, TeamMode.CA_NO]
    return MatrixRequest(tuple(points), matrix_needs(modes, len(points) - 2))


def test_prefetched_matrix_never_calls_network_and_tolerates_reordering(make_geo):
    server = MatrixServer()
    geo = make_geo(server)
    pre = GoongMatrix(geo, min_interval_s=0).prefetch(_req())
    sent = len(server.requests)
    assert pre.summary()["live_calls"] == sent
    assert pre.summary()["fallback_modes"] == []
    # cùng bài toán nhưng bớt một sự vụ và đảo thứ tự: tra theo cặp tọa độ nên vẫn dùng được
    jobs = list(reversed(JOBS[1:]))
    pts = TEAMS + jobs
    rows, cols = matrix_needs([TeamMode.DUONG_BO, TeamMode.CA_NO], len(jobs))[TeamMode.DUONG_BO]
    matrix, note = pre.durations_s(pts, TeamMode.DUONG_BO, rows=rows, cols=cols)
    assert note == "Goong car (live)"
    assert matrix[0][2] == fake_duration(pts[0], pts[2])
    boat, boat_note = pre.durations_s(pts, TeamMode.CA_NO)
    assert boat == HaversineMatrix().durations_s(pts, TeamMode.CA_NO)[0]
    assert boat_note.startswith("ước lượng đường chim bay")
    assert len(server.requests) == sent


def test_prefetched_matrix_falls_back_when_a_new_point_appears(make_geo):
    geo = make_geo(MatrixServer())
    pre = GoongMatrix(geo, min_interval_s=0).prefetch(_req())
    pts = [*POINTS, (12.99, 109.31)]
    rows, cols = matrix_needs([TeamMode.DUONG_BO, TeamMode.CA_NO], len(pts) - 2)[TeamMode.DUONG_BO]
    matrix, note = pre.durations_s(pts, TeamMode.DUONG_BO, rows=rows, cols=cols)
    assert matrix == HaversineMatrix().durations_s(pts, TeamMode.DUONG_BO)[0]
    assert note.endswith("(không dùng Goong: danh sách điểm đổi trong lúc lấy ma trận)")


# ------------------------------------------------------------------ đi hết đường tới solver
def _incident(lat: float, lon: float) -> Incident:
    now = datetime(2025, 11, 19, 21, 0, tzinfo=UTC)
    inc = Incident(
        report_ids=["m"],
        location=Location(lat=lat, lon=lon, resolution=LocationResolution.TOA_DO, confidence=0.9),
        first_reported_at=now,
        last_update_at=now,
        people_count=2,
    )
    inc.triage = TriageDecision(
        incident_id=inc.incident_id,
        urgency=80,
        credibility=0.5,
        actionability=0.6,
        criteria={},
        category=Priority.P1,
        abstained=False,
        rule_hits=["R_TINH_MANG_X"],
        rationale_vi="x",
        evidence_ids=["e"],
        ruleset_version="r",
        model_version="m",
    )
    return inc


def test_plan_with_goong_road_matrix_has_per_mode_closures(make_geo):
    from cuunan.dispatch.solver import matrix_request

    geo = make_geo(MatrixServer())
    incidents = [_incident(lat, lon) for lat, lon in JOBS[:4]]
    teams = [
        Team(
            team_id="road",
            name="Đường bộ (tổng hợp)",
            mode=TeamMode.DUONG_BO,
            capacity=8,
            lat=13.08,
            lon=109.29,
        ),
        Team(team_id="boat", name="Ca nô (tổng hợp)", mode=TeamMode.CA_NO, capacity=8, lat=12.95, lon=109.27),
    ]
    req = matrix_request(incidents, teams)
    assert req is not None
    pre = GoongMatrix(geo, min_interval_s=0).prefetch(req)
    assert isinstance(pre, PrefetchedMatrix)
    plan = plan_dispatch(incidents, teams, datetime(2025, 11, 19, 21, 0, tzinfo=UTC), matrix=pre)
    assert plan.closures_snapshot == (
        "duong_bo: Goong car (live) · ca_no: ước lượng đường chim bay ×1,4 ở 12 km/h · chưa tính vùng ngập"
    )
    road = [a for a in plan.assignments if a.team_id == "road"]
    assert road  # đội đường bộ có việc; điểm đầu tiên của tuyến: ETA = đúng thời gian Goong (giả)
    first = next(i for i in incidents if i.incident_id == road[0].incident_id)
    assert first.location.lat is not None
    assert first.location.lon is not None
    goong_s = fake_duration((13.08, 109.29), (first.location.lat, first.location.lon))
    assert road[0].eta_minutes == max(round(goong_s / 60, 1), 1.0)


def test_prefetch_never_raises_even_if_the_source_breaks(make_geo, monkeypatch):
    geo = make_geo(forbid_network)
    gm = GoongMatrix(geo, min_interval_s=0)

    def boom(*a, **k):
        raise ValueError("hỏng bất ngờ")

    monkeypatch.setattr(gm, "compute", boom)
    pre = gm.prefetch(_req())
    assert pre.summary()["fallback_modes"] == ["duong_bo"]
    matrix, note = pre.durations_s(POINTS, TeamMode.DUONG_BO)
    assert matrix == HaversineMatrix().durations_s(POINTS, TeamMode.DUONG_BO)[0]
    assert note.endswith("(không dùng Goong: nguồn ma trận lỗi)")


def test_calls_left_combines_own_cap_and_key_quota(make_geo):
    server = MatrixServer()
    server.remaining = 996  # sau lượt gọi: X-RateLimit-Remaining = 995 → khóa đã dùng 5 lượt hôm nay
    geo = make_geo(server, geo_daily_limit=800)
    assert geo.calls_left() == 800
    geo.distance_matrix([TEAMS[0]], [JOBS[0]], "car")
    assert geo.calls_left() == min(800 - 1, 800 - 5)
