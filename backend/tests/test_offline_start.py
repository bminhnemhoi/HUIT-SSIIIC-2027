"""Lệnh khởi động gói demo (F27, ``infra/offline/start.sh``) chọn đúng dịch vụ: chạy thật tệp lệnh với docker và curl giả.

Chung kết chạy chỉ bộ quy tắc (Vai A, 24/12/2026): gói có kèm mô hình thì mặc định cũng không nạp, không bật và không đòi
cổng của ollama; mô hình chỉ bật khi người vận hành đặt ``CUUNAN_LLM_PROVIDER=ollama``.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
from pathlib import Path

import pytest

OFFLINE = Path(__file__).resolve().parents[2] / "infra" / "offline"
SH = shutil.which("sh")
BASH = next((p for p in (Path(SH or "x").parent / n for n in ("bash", "bash.exe")) if p.is_file()), None)
pytestmark = pytest.mark.skipif(BASH is None, reason="không có bash cạnh sh trên PATH")

DOCKER = """#!/usr/bin/env bash
echo "[${COMPOSE_PROFILES:-}] $*" >> "$DOCKER_LOG"
[ "$1 $2" = "image inspect" ] && exit 1
exit 0
"""
CURL = """#!/usr/bin/env bash
case "$*" in
  *basemap-status*) echo '{"tiles":true,"labels":true}' ;;
  *) echo '{"status":"ok","ledger_valid":true,"mode":"OFFLINE"}' ;;
esac
"""


def _busy(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


@pytest.fixture
def bundle(tmp_path):
    if _busy(8000) or _busy(3000):
        pytest.skip("cổng 8000 hoặc 3000 đang có dịch vụ khác")
    root = tmp_path / "goi"
    for d in ("infra/offline", "images", "models"):
        (root / d).mkdir(parents=True)
    for f in ("start.sh", "demo.env", "compose.offline.yml"):
        (root / "infra/offline" / f).write_bytes((OFFLINE / f).read_bytes().replace(b"\r\n", b"\n"))
    for f in (
        "images/cuunan-api.tar",
        "images/cuunan-web.tar",
        "images/ollama.tar",
        "models/ollama-models.tar",
    ):
        (root / f).write_bytes(b"x")
    (root / "SHA256SUMS").write_bytes(b"")
    stubs = tmp_path / "bin"
    stubs.mkdir()
    for name, text in (("docker", DOCKER), ("curl", CURL)):
        (stubs / name).write_bytes(text.encode())
        (stubs / name).chmod(0o755)
    return root


def _start(bundle: Path, **extra: str) -> tuple[int, str, str]:
    log = bundle.parent / "docker.log"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CUUNAN_", "COMPOSE_"))}
    env |= {
        "PATH": f"{bundle.parent / 'bin'}{os.pathsep}{env['PATH']}",
        "DOCKER_LOG": log.as_posix(),
        **extra,
    }
    # sha256sum từ chối danh sách rỗng, nên ghi mã băm thật của một tệp trong gói
    subprocess.run([str(BASH), "-c", "sha256sum images/*.tar > SHA256SUMS"], cwd=bundle, env=env, check=True)
    out = subprocess.run(
        [str(BASH), "infra/offline/start.sh"],
        cwd=bundle,
        env=env,
        capture_output=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    return out.returncode, out.stdout + out.stderr, log.read_text(encoding="utf-8") if log.exists() else ""


@pytest.fixture
def ollama_port_taken():
    """Laptop demo hay có sẵn ollama chạy ngoài gói: chiếm cổng 11434 (đang bận sẵn thì càng đúng ca cần thử)."""
    with socket.socket() as s:
        if not _busy(11434):
            s.bind(("127.0.0.1", 11434))
            s.listen(8)
        yield


def test_default_start_is_rules_only_even_when_ollama_already_runs(bundle, ollama_port_taken):
    code, out, log = _start(bundle)
    assert code == 0, out
    assert "SẴN SÀNG" in out
    assert "[web] compose" in log
    assert "ollama" not in "".join(line for line in log.splitlines() if " load " in line or " up " in line)
    assert "[web,ollama]" not in log


def test_model_needs_its_port(bundle, ollama_port_taken):
    code, out, log = _start(bundle, CUUNAN_LLM_PROVIDER="ollama")
    assert code == 1
    assert "Cổng 11434 đang bận." in out
    assert " up " not in log


def test_model_starts_on_request(bundle):
    if _busy(11434):
        pytest.skip("cổng 11434 đang có ollama của máy")
    code, out, log = _start(bundle, CUUNAN_LLM_PROVIDER="ollama")
    assert code == 0, out
    assert "load -q -i images/ollama.tar" in log
    assert any(line.startswith("[web,ollama]") and " up " in line for line in log.splitlines())


def test_model_request_without_model_in_bundle_is_refused(bundle):
    (bundle / "images/ollama.tar").unlink()
    code, out, log = _start(bundle, CUUNAN_LLM_PROVIDER="ollama")
    assert code == 1
    assert "chỉ có bộ quy tắc" in out
    assert " up " not in log
