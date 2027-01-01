"""Lệnh bật máy chủ Chung kết (``tools/chung_ket.py``): đúng cấu hình đã chốt, và không để biến sót lại đổi cấu hình."""

import os
import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import chung_ket  # noqa: E402

from cuunan.api import main as api  # noqa: E402
from cuunan.config import Settings  # noqa: E402


@pytest.fixture(autouse=True)
def _restore_environment(monkeypatch):
    before = dict(os.environ)
    yield
    os.environ.clear()
    os.environ.update(before)


def test_the_settings_are_the_ones_agreed_for_the_final(monkeypatch):
    for key, value in chung_ket.final_env().items():
        monkeypatch.setenv(key, value)
    s = Settings(_env_file=None)
    assert (s.mode.value, s.llm_provider.value) == ("OFFLINE", "none")
    assert s.second_reader is True  # Vai A quyết 25/12/2026
    assert (
        s.router == "none"
    )  # bật "local" là việc Vai A quyết (ADR-0010): xe đi đường thật nhưng mỗi đội xe chỉ nhận một điểm
    assert (s.store_backend, s.checkpoint_backend, s.persist_ledger) == ("sqlite", "sqlite", True)


def test_leftover_variables_do_not_change_the_final_settings(monkeypatch, capsys):
    monkeypatch.setenv("CUUNAN_SECOND_READER", "false")
    monkeypatch.setenv("CUUNAN_LLM_PROVIDER", "ollama")
    monkeypatch.setenv("CUUNAN_ROUTER", "local")
    monkeypatch.setattr(chung_ket, "port_free", lambda: True)
    seen = {}
    monkeypatch.setattr(api, "run", lambda: seen.update(os.environ))
    assert chung_ket.main([]) == 0
    assert (seen["CUUNAN_SECOND_READER"], seen["CUUNAN_LLM_PROVIDER"]) == ("true", "none")
    assert seen["CUUNAN_ROUTER"] == "none"
    out = capsys.readouterr().out
    assert "Người đọc thứ hai: BẬT (bộ phân loại thống kê" in out


def test_a_busy_port_stops_before_the_server_starts(monkeypatch, capsys):
    monkeypatch.setattr(chung_ket, "port_free", lambda: False)
    monkeypatch.setattr(api, "run", lambda: pytest.fail("không được bật máy chủ"))
    assert chung_ket.main([]) == 1
    assert "ĐANG BẬN" in capsys.readouterr().out


def test_a_missing_map_warns_but_does_not_stop_the_server(monkeypatch, capsys):
    monkeypatch.setattr(chung_ket, "port_free", lambda: True)
    monkeypatch.setattr(chung_ket, "check_files", lambda: [(False, "Nền và nhãn bản đồ có sẵn trên máy")])
    started = []
    monkeypatch.setattr(api, "run", lambda: started.append(1))
    assert chung_ket.main(["--kiem"]) == 1
    assert not started
    assert chung_ket.main([]) == 0
    assert started
    assert "[CHƯA] Nền và nhãn bản đồ" in capsys.readouterr().out


def test_road_files_are_checked_only_when_routing_is_on(tmp_path):
    """Bật tìm đường mà một tệp cụt thì cả vùng đó về ước lượng, dù tệp còn lại vẫn tốt."""
    env = chung_ket.final_env()
    assert chung_ket.check_roads(env, tmp_path) == []
    local = env | {"CUUNAN_ROUTER": "local"}
    [(ok, text)] = chung_ket.check_roads(local, tmp_path)
    assert (ok, "thiếu tệp" in text) == (False, True)
    good = ROOT / "data/reference/road_graph/mien-trung.npz"
    (tmp_path / good.name).write_bytes(good.read_bytes())
    assert chung_ket.check_roads(local, tmp_path) == [(True, "Mạng đường: đọc được cả 1 tệp")]
    (tmp_path / "dak-lak.npz").write_bytes(b"")
    [(ok, text)] = chung_ket.check_roads(local, tmp_path)
    assert (ok, "dak-lak.npz" in text) == (False, True)


def test_port_check_sees_a_listening_server():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        assert chung_ket.port_free(s.getsockname()[1]) is False


def test_a_config_file_without_the_second_reader_is_refused(tmp_path):
    broken = tmp_path / "demo.env"
    broken.write_text("CUUNAN_MODE=OFFLINE\nCUUNAN_LLM_PROVIDER=none\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="CUUNAN_SECOND_READER"):
        chung_ket.final_env(broken)
