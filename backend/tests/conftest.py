"""Đồ gá kiểm thử: thư mục dữ liệu tạm có đội và vùng ngập tổng hợp, đồng hồ điều khiển được."""

from __future__ import annotations

import atexit
import json
import sys
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from pydantic import SecretStr

from cuunan.config import LlmProvider, OperatingMode, Settings
from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor
from cuunan.ledger import DecisionLedger
from cuunan.service import CommandCenter
from cuunan.store import sqlite as sqlite_store
from tests.app_state import app_state_restored
from tests.netguard import NetworkGuard
from tests.pilot_db import pilot_db  # noqa: F401  (fixture CSDL thí điểm, F02 US4)

TZ = timezone(timedelta(hours=7))
T0 = datetime(2025, 11, 19, 21, 0, tzinfo=TZ)

TEAMS = [
    {
        "team_id": "doi-ca-no-1",
        "name": "Ca nô tình nguyện 1 (tổng hợp)",
        "mode": "ca_no",
        "capacity": 8,
        "skills": ["cuu_nan_duong_thuy"],
        "lat": 12.95,
        "lon": 109.27,
    },
    {
        "team_id": "doi-dan-quan-2",
        "name": "Dân quân xã 2 (tổng hợp)",
        "mode": "duong_bo",
        "capacity": 12,
        "skills": ["so_cuu"],
        "lat": 13.08,
        "lon": 109.29,
    },
]
# Vùng ngập tổng hợp phủ quanh tâm xã Hòa Thịnh (12.8896, 109.257)
FLOOD = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {"zone_id": "Z-TEST-1", "source": "synthetic", "depth_class": "1-2m"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [[109.22, 12.86], [109.30, 12.86], [109.30, 12.92], [109.22, 12.92], [109.22, 12.86]]
                ],
            },
        }
    ],
}


# Bộ chặn mạng (``tests/netguard.py``) cài ngay khi nạp conftest, trước khi thu thập kiểm thử, và KHÔNG gỡ: luồng nền
# của thư viện còn chạy sau kiểm thử cuối, lúc tiến trình thoát (ví dụ bộ gửi vết chạy của LangSmith), cũng bị chặn.
_NETWORK_GUARD = NetworkGuard()
_NETWORK_GUARD.install(pytest.MonkeyPatch())


def pytest_sessionfinish(session: pytest.Session) -> None:
    """Lần thử sau kiểm thử cuối (luồng nền của thư viện) làm cả phiên kiểm thử thất bại."""
    report = _NETWORK_GUARD.session_report()
    if report:
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
        print(f"\n{report}", file=sys.stderr)


@atexit.register
def _report_attempts_at_exit() -> None:
    """Lần thử lúc tiến trình thoát, sau khi phiên kiểm thử đã kết thúc: vẫn bị chặn, và in ra để người chạy thấy."""
    report = _NETWORK_GUARD.session_report("lúc tiến trình thoát")
    if report:
        print(report, file=sys.stderr)


@pytest.fixture(scope="session")
def network_guard() -> NetworkGuard:
    """Cả phiên kiểm thử: mọi kết nối ra ngoài máy bị chặn và ghi lại; loopback vẫn đi."""
    return _NETWORK_GUARD


@pytest.fixture(autouse=True)
def _no_outbound_network(network_guard: NetworkGuard) -> Iterator[None]:
    """Lưới an toàn bất biến 7: kiểm thử nào có một lần thử kết nối ra ngoài máy thì báo lỗi, dù lỗi mạng bị nuốt.

    Lần thử ghi được trước khi kiểm thử bắt đầu (lúc thu thập, giữa hai kiểm thử) cũng báo lỗi, không bị xóa im lặng.
    """
    network_guard.check_before_test()
    yield
    network_guard.check_after_test()


@pytest.fixture(scope="module", autouse=True)
def _app_state_stays_in_its_file() -> Iterator[None]:
    """Mức tệp: dựng trước và dọn sau cả các ``TestClient`` mở cho cả tệp."""
    with app_state_restored():
        yield


@pytest.fixture(autouse=True)
def _every_change_is_seen_by_the_cheap_check(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Kho bền tìm dòng đã đổi bằng cách so danh tính từng trường. Trong kiểm thử, mọi dòng còn được so bằng JSON ở mọi lần
    ghi: mã nào sửa tại chỗ một đối tượng nằm trong sự vụ thì kiểm thử của nó báo hỏng ở đây."""
    monkeypatch.setattr(sqlite_store, "RECHECK_PER_COMMIT", 1_000_000)
    monkeypatch.setattr(sqlite_store._Part, "missed", 0)
    yield
    assert sqlite_store._Part.missed == 0, "có đối tượng bên trong bị sửa tại chỗ: hãy thay nó (model_copy)"


class Clock:
    def __init__(self, t: datetime = T0) -> None:
        self.t = t

    def __call__(self) -> datetime:
        return self.t

    def advance(self, **kw: float) -> datetime:
        self.t += timedelta(**kw)
        return self.t


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    ref = tmp_path / "data" / "reference"
    ref.mkdir(parents=True)
    (ref / "teams.json").write_text(json.dumps(TEAMS, ensure_ascii=False), encoding="utf-8")
    (ref / "flood_zones.geojson").write_text(json.dumps(FLOOD), encoding="utf-8")
    return tmp_path / "data"


@pytest.fixture
def settings(data_dir: Path, tmp_path: Path) -> Settings:
    # _env_file=None + giá trị tường minh: kiểm thử không bao giờ đọc backend/.env (có thể chứa khóa thật)
    return Settings(
        _env_file=None,
        mode=OperatingMode.OFFLINE,
        llm_provider=LlmProvider.NONE,
        data_dir=data_dir,
        state_dir=tmp_path / ".state",
        llm_cache_path=tmp_path / "cache" / "llm.json",
        # F03 T016: kiểm thử chạy trên kho bộ nhớ dù máy dev đặt CUUNAN_STORE_BACKEND=sqlite; bản bền có kiểm thử riêng
        store_backend="memory",
        checkpoint_backend="memory",
        operating_provinces=["Đắk Lắk"],
        # F21: ảnh và bộ đệm mô tả ảnh của kiểm thử nằm trong thư mục tạm, không ghi vào backend/.data của repo
        media_dir=tmp_path / "media",
        vision_cache=tmp_path / "cache" / "vision.json",
        geo_provider="none",
        goong_api_key=None,
        # F05: khóa HMAC tổng hợp của mã liên lạc, để kiểm thử chuyển sang ONLINE (bắt buộc có khóa) vẫn dựng được
        contact_key=SecretStr("khoa-lien-lac-kiem-thu"),
        # F30: cổng SMS giả lập của máy chủ chạy hai luồng nền; test_sms_twoway.py và test_channel_runtime.py tự bật
        sms_channel="none",
        geo_cache_path=None,
        routing_provider="haversine",
    )


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def center(settings: Settings, clock: Clock) -> CommandCenter:
    return CommandCenter(settings, use_configured_client=False, clock=clock)


@pytest.fixture
def commander() -> Actor:
    return Actor(ActorKind.HUMAN, "chi-huy-a", Role.CHI_HUY)


@pytest.fixture
def operator() -> Actor:
    return Actor(ActorKind.HUMAN, "truc-xa-b", Role.TRUC_XA)


@pytest.fixture
def team_lead() -> Actor:
    return Actor(ActorKind.HUMAN, "doi-truong-c", Role.DOI_TRUONG)


@pytest.fixture
def ledger_with() -> Callable[..., DecisionLedger]:
    """F02 T002: dựng nhật ký ``n`` bản ghi hệ thống tổng hợp; có ``path`` thì ghi kèm ra tệp lưu (JSONL)."""

    def build(n: int, path: Path | None = None) -> DecisionLedger:
        ledger = DecisionLedger(path)
        for k in range(n):
            ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="kiem-thu",
                action=f"TEST:{k}",
                payload={"k": k, "vi": "Hòa Thịnh"},
                at=T0 + timedelta(seconds=k),
            )
        return ledger

    return build


@pytest.fixture
def checkin_template(monkeypatch: pytest.MonkeyPatch):
    """F32: mẫu ``DIEM_DANH`` đã duyệt, cố định trong phạm vi một kiểm thử (kiểm thử không phụ thuộc người duyệt thật)."""
    from dataclasses import replace

    from cuunan.comms import templates

    tpl = replace(templates.CHECKIN_TEMPLATES["DIEM_DANH"], approved_by="kiem-thu", approved_at="2026-12-18")
    monkeypatch.setitem(templates.CHECKIN_TEMPLATES, "DIEM_DANH", tpl)
    return tpl


class SpanSink:
    """F25 T004: truy vết bật, ghi vào bộ nhận trong bộ nhớ; ``spans()`` trả các đoạn đã đóng."""

    def __init__(self, settings: Settings) -> None:
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

        from cuunan.obs import Tracing

        self.settings = settings.model_copy(update={"trace_enabled": True})
        self.exporter = InMemorySpanExporter()
        self.tracing = Tracing(self.settings, exporter=self.exporter)

    def center(self, **kwargs: object) -> CommandCenter:
        return CommandCenter(self.settings, tracing=self.tracing, use_configured_client=False, **kwargs)  # pyright: ignore[reportArgumentType]

    def spans(self) -> list:
        return list(self.exporter.get_finished_spans())


@pytest.fixture
def span_sink(settings: Settings) -> Iterator[SpanSink]:
    pytest.importorskip("opentelemetry.sdk")
    sink = SpanSink(settings)
    yield sink
    sink.tracing.shutdown()
