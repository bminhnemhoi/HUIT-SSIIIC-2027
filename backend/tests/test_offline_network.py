"""Bất biến 6 và 7: chế độ OFFLINE với bộ quy tắc không mở kết nối nào ra ngoài máy, kể cả khi máy đang có mạng.

Lỗi đã gặp: ``vietnamadminunits`` (``convert_address``) hỏi ArcGIS (geopy → requests → ``geocode.arcgis.com``) khi
xã cũ bị chia cho nhiều đơn vị mới và địa chỉ có phần đường phố. Địa chỉ người dân gửi (có thể kèm thông tin cá
nhân) rời khỏi máy, và kết quả phụ thuộc vào mạng. ``network_guard`` (``tests/conftest.py``) chặn và ghi lại mọi
lần thử kết nối ra ngoài máy; thư viện nuốt lỗi mạng nên các kiểm thử xem danh sách ``attempts``.
"""

from __future__ import annotations

import asyncio
import socket

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import LlmProvider, OperatingMode, get_settings
from cuunan.domain.enums import Channel
from cuunan.geo import AdminResolver, locate
from cuunan.geo.admin import convert_address
from cuunan.replay import ReplayRunner, evaluate, list_scenarios, load_scenario
from cuunan.service import CommandCenter
from tests.intake_helpers import wait_for_incident
from tests.netguard import NetworkGuard, is_local_host

# Chuỗi địa chỉ thư viện gửi cho ArcGIS khi phát lại S1 (bằng chứng của lần tích hợp trước)
SPLIT_WARD_WITH_STREET = "Khẩn: 2 Ông Bà 82 Và 85 Tuổi Liệt Giường Ở, Xã Hòa An, Huyện Phú Hòa, Tỉnh Phú Yên"
# Tin S1-0063 của kịch bản (tổng hợp): xã Hòa An cũ đã chia cho nhiều phường mới, câu có phần "đường phố"
S1_0063 = (
    "KHẨN: 2 ông bà 82 và 85 tuổi liệt giường ở xã Hòa An, huyện Phú Hòa, nước ngang ngực! Ai có ca nô đi giúp."
    " SĐT người nhà 0900000412. Share giùm cho nhiều người biết!!!"
)


# ------------------------------------------------------------------ bộ chặn tự kiểm


def test_guard_blocks_outbound_and_lets_loopback_through(network_guard: NetworkGuard):
    with pytest.raises(OSError, match="ngoài máy"):
        socket.create_connection(("geocode.arcgis.com", 443), timeout=1)
    with pytest.raises(OSError, match="ngoài máy"):
        socket.getaddrinfo("example.com", 80)
    with socket.socket() as s, pytest.raises(OSError, match="ngoài máy"):
        s.connect(("192.0.2.1", 80))  # TEST-NET-1
    assert len(network_guard.attempts) == 3
    network_guard.attempts.clear()  # chủ ý thử ở trên, không phải lỗi rò mạng

    a, b = socket.socketpair()  # Windows: dựng bằng kết nối loopback
    with a, b:
        a.sendall(b"ok")
        assert b.recv(2) == b"ok"
    assert network_guard.attempts == []


# Tên miền .invalid không bao giờ có thật (RFC 6761); 192.0.2.1 thuộc TEST-NET-1 (RFC 5737), không định tuyến được
NO_SUCH_HOST = "khong-co-may-nay.invalid"
TEST_NET = "192.0.2.1"


def test_guard_blocks_name_lookups_and_datagrams_that_skip_the_patched_functions(network_guard: NetworkGuard):
    """``gethostbyname``, ``gethostbyaddr``, ``getnameinfo`` và gói UDP ``sendto`` không đi qua ``getaddrinfo`` hay
    ``connect`` đã thay: bộ chặn bắt chúng bằng móc kiểm toán của Python (``sys.addaudithook``)."""
    calls = [
        lambda: socket.gethostbyname(NO_SUCH_HOST),
        lambda: socket.gethostbyname_ex(NO_SUCH_HOST),
        lambda: socket.gethostbyaddr(TEST_NET),
        lambda: socket.getnameinfo((TEST_NET, 80), 0),
    ]
    for call in calls:
        with pytest.raises(OSError, match="ngoài máy"):
            call()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp, pytest.raises(OSError, match="ngoài máy"):
        udp.sendto(b"x", (TEST_NET, 53))
    assert len(network_guard.attempts) == 5
    network_guard.attempts.clear()  # chủ ý thử ở trên, không phải lỗi rò mạng

    with (
        socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as rx,
        socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as tx,
    ):
        rx.bind(("127.0.0.1", 0))
        tx.sendto(b"ok", rx.getsockname())
        assert rx.recv(2) == b"ok"
    assert socket.gethostbyname("localhost") in ("127.0.0.1", "::1")
    assert network_guard.attempts == []


def test_guard_blocks_asyncio_connections_to_an_ip_literal(network_guard: NetworkGuard):
    """asyncio không hỏi DNS khi địa chỉ là IP. Trên Windows, vòng lặp Proactor nối bằng ``ConnectEx``, không qua
    ``socket.socket.connect``; trên máy khác vòng lặp selector gọi ``sock.connect``. Cả hai phải bị chặn."""

    async def outbound() -> None:
        await asyncio.wait_for(asyncio.open_connection(TEST_NET, 80), timeout=2)

    async def outbound_datagram() -> None:
        loop = asyncio.get_running_loop()
        transport, _ = await loop.create_datagram_endpoint(
            asyncio.DatagramProtocol, local_addr=("0.0.0.0", 0)
        )
        try:
            transport.sendto(b"x", (TEST_NET, 53))
            await asyncio.sleep(0.05)
        finally:
            transport.close()

    with pytest.raises(OSError, match="ngoài máy"):
        asyncio.run(outbound())
    asyncio.run(outbound_datagram())  # lỗi gửi UDP của asyncio chỉ được ghi log, không ném ra
    assert len(network_guard.attempts) == 2
    network_guard.attempts.clear()  # chủ ý thử ở trên, không phải lỗi rò mạng

    async def loopback() -> bytes:
        async def echo(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
            writer.write(await reader.read(2))
            await writer.drain()
            writer.close()

        server = await asyncio.start_server(echo, "127.0.0.1", 0)
        async with server:
            port = server.sockets[0].getsockname()[1]
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(b"ok")
            await writer.drain()
            data = await reader.read(2)
            writer.close()
            await writer.wait_closed()
            return data

    assert asyncio.run(loopback()) == b"ok"
    assert network_guard.attempts == []


def test_guard_reports_attempts_made_outside_a_test():
    """Lần thử lúc thu thập kiểm thử hay giữa hai kiểm thử (luồng nền của thư viện) không được xóa im lặng: kiểm
    thử kế tiếp báo lỗi ngay ở bước chuẩn bị; lần thử sau kiểm thử cuối thì phiên kiểm thử báo lỗi khi kết thúc."""
    guard = NetworkGuard()
    guard.check_before_test()  # chưa có gì: không báo
    guard.attempts.append(f"connect {TEST_NET!r}:80")
    with pytest.raises(pytest.fail.Exception, match="ngoài khoảng chạy của một kiểm thử"):
        guard.check_before_test()
    assert guard.attempts == []

    guard.attempts.append(f"connect {TEST_NET!r}:80")
    with pytest.raises(pytest.fail.Exception, match="kiểm thử đã thử kết nối ra ngoài máy"):
        guard.check_after_test()
    assert guard.attempts == []

    assert guard.session_report() is None
    guard.attempts.append(f"sendto {TEST_NET!r}:53")
    report = guard.session_report()
    assert report is not None
    assert "sau kiểm thử cuối" in report
    assert TEST_NET in report
    assert guard.attempts == []


@pytest.mark.parametrize(
    ("host", "local"),
    [
        ("127.0.0.1", True),
        ("::1", True),
        ("[::1]", True),
        ("localhost", True),
        ("api.localhost", True),
        (None, True),
        ("", True),
        ("0.0.0.0", True),
        ("geocode.arcgis.com", False),
        ("192.168.1.10", False),
        ("10.0.0.2", False),
    ],
)
def test_guard_local_host_rule(host, local):
    assert is_local_host(host) is local


# ------------------------------------------------------------------ (a) bộ giải địa chỉ


def test_library_geocoder_hooks_answer_none_without_network(network_guard: NetworkGuard):
    from vietnamadminunits.converter import converter_2025
    from vietnamadminunits.parser import utils

    assert converter_2025.get_geo_location(SPLIT_WARD_WITH_STREET) is None
    assert utils.get_geo_location(SPLIT_WARD_WITH_STREET) is None
    assert utils.geolocator.geocode(SPLIT_WARD_WITH_STREET) is None
    assert network_guard.attempts == []


def test_split_old_ward_with_a_street_part_resolves_offline(network_guard: NetworkGuard):
    unit = convert_address(SPLIT_WARD_WITH_STREET)
    assert (unit.ward, unit.ward_code) == ("Phường Tuy Hòa", "22015")  # đơn vị mới mặc định của thư viện
    resolver = AdminResolver(["Đắk Lắk"], area_hint=["Phú Yên"])
    match = resolver.resolve(S1_0063)
    assert match is not None
    assert match.ward_code == "22015"
    assert locate(S1_0063, resolver).commune_code == "22015"
    assert network_guard.attempts == []


def test_split_old_ward_never_reaches_the_arcgis_geocoder(network_guard: NetworkGuard, monkeypatch):
    """Chuyển từ ``test_geo_offline.py`` (PR #27): kể cả một đối tượng ``ArcGIS`` mới tạo ở chỗ khác trong thư viện
    cũng không được hỏi. Bắt ở lớp ``geopy``, trước cả bộ chặn mạng."""
    import geopy.geocoders

    calls: list[str] = []

    def spy(self, query, *args, **kwargs):
        calls.append(str(query))
        raise AssertionError("gọi dịch vụ định vị trực tuyến")

    monkeypatch.setattr(geopy.geocoders.ArcGIS, "geocode", spy)
    resolver = AdminResolver(["Đắk Lắk"], area_hint=["Phú Yên"])
    assert locate(S1_0063, resolver).commune_code == "22015"
    assert convert_address(SPLIT_WARD_WITH_STREET).ward_code == "22015"
    assert calls == []
    assert network_guard.attempts == []


# ------------------------------------------------------------------ (b) phát lại S1 OFFLINE trong tiến trình


@pytest.mark.skipif(
    "S1-dong-dak-lak-2025-11" not in list_scenarios(get_settings().data_dir), reason="chưa có S1"
)
def test_offline_s1_replay_makes_no_outbound_connection(network_guard: NetworkGuard, tmp_path):
    s = get_settings().model_copy(
        update={
            "mode": OperatingMode.OFFLINE,
            "llm_provider": LlmProvider.NONE,
            "persist_ledger": False,
            "llm_cache_path": tmp_path / "llm.json",
        }
    )
    center = CommandCenter(s)  # như ``cuunan-replay --provider none``: máy khách theo cấu hình (không có)
    assert center.llm_provider == "none"
    scenario = load_scenario(s.data_dir, "S1-dong-dak-lak-2025-11")
    status = ReplayRunner(center).run_sync(scenario)
    assert not status.errors
    assert evaluate(center, scenario)["ledger_valid"]
    assert network_guard.attempts == []


# ------------------------------------------------------------------ (c) cổng người dân qua API


def test_portal_message_through_the_api_makes_no_outbound_connection(
    settings, monkeypatch, network_guard: NetworkGuard
):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as client:
        r = client.post(
            "/api/messages",
            json={"text": S1_0063, "channel": "web", "sender_kind": "tinh_nguyen", "phone": "0900000412"},
        )
        assert r.status_code == 201, r.text
        wait_for_incident(client, r.json()["ticket_code"])
    assert network_guard.attempts == []


# ------------------------------------------------------------------ vết chạy LangGraph (LangSmith)


def test_offline_center_turns_off_langsmith_tracing_set_in_the_environment(settings, monkeypatch):
    """LangGraph gửi vết chạy của đồ thị sang LangSmith (``api.smith.langchain.com``) khi môi trường có
    ``LANGSMITH_TRACING=true``, bất kể ``CUUNAN_MODE``. OFFLINE phải tắt đường này. Kiểm thử không chạy đồ thị
    nào: chỉ hỏi LangSmith có bật vết hay không, nên không có gì để gửi đi."""
    langsmith = pytest.importorskip("langsmith")
    from langsmith.utils import get_env_var, tracing_is_enabled

    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    langsmith.configure(enabled=None)  # về mặc định: biến môi trường quyết định
    get_env_var.cache_clear()  # LangSmith nhớ biến môi trường đã đọc
    try:
        assert tracing_is_enabled() is True  # chỉ biến môi trường cũng đủ bật vết
        CommandCenter(settings, use_configured_client=False)
        assert tracing_is_enabled() is False
    finally:
        get_env_var.cache_clear()


@pytest.mark.parametrize(
    ("legacy", "value"), [("LANGCHAIN_TRACING", "true"), ("LANGCHAIN_HANDLER", "langchain")]
)
def test_offline_ingest_still_runs_when_legacy_langchain_tracing_is_also_set(
    settings, monkeypatch, network_guard: NetworkGuard, legacy, value
):
    """Máy có cả biến cũ của vết chạy v1 (``LANGCHAIN_TRACING`` hay ``LANGCHAIN_HANDLER``) lẫn ``LANGSMITH_TRACING``.
    Tắt vết v2 mà còn biến v1 thì langchain-core ném ``RuntimeError`` ("LangChainTracerV1 is no longer supported") ở
    mọi lần chạy đồ thị, và demo OFFLINE dừng ngay tin đầu. OFFLINE phải nhận tin bình thường và không gửi vết nào."""
    langsmith = pytest.importorskip("langsmith")
    from langsmith.utils import get_env_var

    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv(legacy, value)
    langsmith.configure(enabled=None)
    get_env_var.cache_clear()
    try:
        center = CommandCenter(settings, use_configured_client=False)
        r = center.ingest("Cứu với nước lên tới mái ở thôn Mỹ Xuân xã Hòa Thịnh", Channel.ZALO)
        assert r.priority == "P1"
    finally:
        get_env_var.cache_clear()
    assert network_guard.attempts == []
