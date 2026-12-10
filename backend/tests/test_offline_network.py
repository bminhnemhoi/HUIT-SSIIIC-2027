"""Bất biến 6 và 7: chế độ OFFLINE với bộ quy tắc không mở kết nối nào ra ngoài máy, kể cả khi máy đang có mạng.

Lỗi đã gặp: ``vietnamadminunits`` (``convert_address``) hỏi ArcGIS (geopy → requests → ``geocode.arcgis.com``) khi
xã cũ bị chia cho nhiều đơn vị mới và địa chỉ có phần đường phố. Địa chỉ người dân gửi (có thể kèm thông tin cá
nhân) rời khỏi máy, và kết quả phụ thuộc vào mạng. ``network_guard`` (``tests/conftest.py``) chặn và ghi lại mọi
lần thử kết nối ra ngoài máy; thư viện nuốt lỗi mạng nên các kiểm thử xem danh sách ``attempts``.
"""

from __future__ import annotations

import socket

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import LlmProvider, OperatingMode, get_settings
from cuunan.domain.enums import Channel
from cuunan.geo import get_resolver, locate
from cuunan.geo.admin import convert_address
from cuunan.replay import ReplayRunner, evaluate, list_scenarios, load_scenario
from cuunan.service import CommandCenter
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
    resolver = get_resolver(("Đắk Lắk",), None, ("Phú Yên",))
    match = resolver.resolve(S1_0063)
    assert match is not None
    assert match.ward_code == "22015"
    assert locate(S1_0063, resolver).commune_code == "22015"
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
