"""Lệnh bật máy chủ Chung kết (``tools/chung_ket.py``): đúng cấu hình đã chốt, và không để biến sót lại đổi cấu hình."""

import http.server
import os
import socket
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import chung_ket  # noqa: E402

from cuunan.api import main as api  # noqa: E402
from cuunan.config import Settings, get_settings  # noqa: E402


@pytest.fixture(autouse=True)
def _clean_process(monkeypatch, tmp_path):
    """Lệnh sửa biến môi trường và đọc cấu hình một lần, như một tiến trình mới. Đứng ở thư mục trống để không gặp ``.env`` thật."""
    before = dict(os.environ)
    for key in [k for k in os.environ if k.startswith("CUUNAN_")]:
        del os.environ[key]
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(chung_ket, "port_problem", lambda *_: None)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
    os.environ.clear()
    os.environ.update(before)


real_port_problem = chung_ket.port_problem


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
    monkeypatch.setenv("CUUNAN_TRIAGE_THETA1", "90")
    seen = {}
    monkeypatch.setattr(api, "run", lambda: seen.update(os.environ))
    assert chung_ket.main([]) == 0
    assert {k: v for k, v in seen.items() if k.startswith("CUUNAN_")} == chung_ket.final_env()
    assert (seen["CUUNAN_SECOND_READER"], seen["CUUNAN_ROUTER"]) == ("true", "none")
    out = capsys.readouterr().out
    assert "Người đọc thứ hai: BẬT (bộ phân loại thống kê" in out
    dropped = next(ln for ln in out.splitlines() if "Đã bỏ biến" in ln)
    assert dropped.endswith("CUUNAN_LLM_PROVIDER, CUUNAN_ROUTER, CUUNAN_SECOND_READER, CUUNAN_TRIAGE_THETA1")
    assert "90" not in dropped  # chỉ nêu tên, không in giá trị


def test_where_the_server_listens_and_writes_is_kept_and_shown(monkeypatch, capsys, tmp_path):
    """Runbook mục 7 và 8 đặt các biến này trước khi chạy lệnh: bỏ đi thì cách chữa cháy trên sân khấu không còn tác dụng."""
    kept = {
        "CUUNAN_API_HOST": "0.0.0.0",
        "CUUNAN_API_PORT": "8010",
        "CUUNAN_CORS_ORIGINS": "http://192.168.1.10:3000",
        "CUUNAN_STATE_DIR": str(tmp_path / "o-khac"),
    }
    for key, value in kept.items():
        monkeypatch.setenv(key, value)
    asked = []
    monkeypatch.setattr(chung_ket, "port_problem", lambda *a: asked.append(a))
    monkeypatch.setattr(api, "run", lambda: None)
    assert chung_ket.main([]) == 0
    assert kept.items() <= os.environ.items()
    assert (8010, "0.0.0.0") in asked
    out = capsys.readouterr().out
    assert "Cổng 8010 còn trống" in out
    assert "Đang bật http://127.0.0.1:8010, nghe ở 0.0.0.0" in out
    assert "Giữ biến của cửa sổ: CUUNAN_API_HOST, CUUNAN_API_PORT" in out


def test_a_settings_file_of_the_machine_is_reported_not_opened(tmp_path, capsys):
    (tmp_path / ".env").write_text("CUUNAN_GHI_CHU_THU=bi-mat\n", encoding="utf-8")
    assert chung_ket.main(["--kiem"]) == 1
    out = capsys.readouterr().out
    assert f"[CHƯA] Có tệp {tmp_path / '.env'}" in out
    assert "bi-mat" not in out
    assert chung_ket.check_env_file(tmp_path / "trong") == []


def test_a_busy_port_stops_before_the_server_starts(monkeypatch, capsys):
    monkeypatch.setattr(chung_ket, "port_problem", lambda *_: chung_ket.BUSY)
    monkeypatch.setattr(api, "run", lambda: pytest.fail("không được bật máy chủ"))
    assert chung_ket.main([]) == 1
    assert "ĐANG BẬN" in capsys.readouterr().out


def test_a_missing_map_warns_but_does_not_stop_the_server(monkeypatch, capsys):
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


@pytest.mark.parametrize(
    ("host", "listening"),
    [("127.0.0.1", True), ("127.0.0.1", False), ("0.0.0.0", True)],
    ids=["dang-nghe", "chiem-chua-nghe", "nghe-moi-dia-chi"],
)
def test_port_check_sees_every_way_a_port_is_taken(host, listening):
    """Chỉ thử nối thì cổng đã bị chiếm mà chưa nghe (máy chủ cũ đang treo) trông như còn trống."""
    with socket.socket() as s:
        s.bind((host, 0))
        if listening:
            s.listen()
        port = s.getsockname()[1]
        assert real_port_problem(port) == chung_ket.BUSY
    assert real_port_problem(port) is None
    assert "không mở được ở 192.0.2.1" in (real_port_problem(port, "192.0.2.1") or "")  # địa chỉ của máy khác


def test_a_port_reserved_by_windows_is_not_called_busy(monkeypatch):
    def refused(*_):
        raise PermissionError(13, "WinError 10013")

    monkeypatch.setattr(chung_ket.socket.socket, "bind", refused)
    assert "giữ riêng" in (real_port_problem(8000) or "")


class _Web(http.server.BaseHTTPRequestHandler):
    """Web nhà của bản dựng ``build``; web lạ (``build`` là None) trả cùng một trang cho mọi đường dẫn."""

    build: str | None = None

    def do_GET(self):
        pages = {"/basemap-status": b'{"tiles":true}', f"/_next/static/{self.build}/_buildManifest.js": b""}
        page = b"<html>" if self.build is None else pages.get(self.path)
        self.send_response(404 if page is None else 200)
        self.end_headers()
        self.wfile.write(page or b"")

    def log_message(self, format, *args):
        pass


@pytest.mark.parametrize(
    ("serving", "built", "said"),
    [
        ("MOI", "MOI\n", "đúng bản vừa dựng"),
        ("CU", "MOI", "là bản khác"),
        ("CU", None, "là bản khác"),
        (None, "MOI", "ĐANG BẬN"),
    ],
    ids=["web-nha", "chua-tat-ban-cu", "cay-chua-dung", "web-la"],
)
def test_only_the_build_of_this_tree_may_hold_the_web_port(monkeypatch, tmp_path, serving, built, said):
    """Khởi động lại máy chủ giữa buổi thì web đang chạy sẵn ở cổng 3000. Dựng lại mà quên tắt web cũ thì sáng thi chạy bản cũ."""
    if built is not None:
        (tmp_path / "web/.next").mkdir(parents=True)
        (tmp_path / "web/.next/BUILD_ID").write_text(built, encoding="utf-8")
    monkeypatch.setattr(_Web, "build", serving)
    monkeypatch.setattr(chung_ket, "port_problem", real_port_problem)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Web) as web:
        threading.Thread(target=web.serve_forever, daemon=True).start()
        monkeypatch.setattr(chung_ket, "WEB_PORT", web.server_address[1])
        ok, shown = chung_ket.check_web_port(tmp_path)
        web.shutdown()
    assert said in shown
    assert ok is (serving == "MOI")


def test_a_web_build_older_than_the_source_is_not_ready(tmp_path):
    source = tmp_path / "web/src/a.tsx"
    build = tmp_path / "web/.next/BUILD_ID"
    test = tmp_path / "web/e2e/a.spec.ts"
    for i, path in enumerate((source, build, test)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x", encoding="utf-8")
        os.utime(path, (1000 + i, 1000 + i))  # ca kiểm mới hơn bản dựng: không đi vào bản dựng
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "web/src", "web/e2e"], cwd=tmp_path, check=True, capture_output=True)
    assert chung_ket.check_web(tmp_path) == (True, "Web đã dựng, mới hơn mọi tệp nguồn")
    os.utime(source, (2000, 2000))
    ok, said = chung_ket.check_web(tmp_path)
    assert not ok
    assert "web/src/a.tsx" in said
    build.unlink()
    assert chung_ket.check_web(tmp_path)[1] == "Web chưa dựng: chạy pnpm build"


def test_the_command_prints_vietnamese_into_a_pipe():
    """``chung_ket.py --help | more`` không có -X utf8: lỗi mã hóa làm máy chủ không lên."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")} | {"PYTHONIOENCODING": "cp1252"}
    done = subprocess.run(
        [sys.executable, str(ROOT / "tools/chung_ket.py"), "--help"],
        env=env,
        capture_output=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
    assert "Kiểm máy" in done.stdout.decode("utf-8")


def test_sizes_are_written_the_vietnamese_way(monkeypatch):
    monkeypatch.setattr(chung_ket.shutil, "disk_usage", lambda _: SimpleNamespace(free=8.5e9))
    assert all("còn 8,5 GB" in said for _, said in chung_ket.check_disks())


def test_a_config_file_without_the_second_reader_is_refused(tmp_path):
    broken = tmp_path / "demo.env"
    broken.write_text("CUUNAN_MODE=OFFLINE\nCUUNAN_LLM_PROVIDER=none\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="CUUNAN_SECOND_READER"):
        chung_ket.final_env(broken)
