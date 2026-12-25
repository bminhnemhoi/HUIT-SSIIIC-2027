"""Lệnh khởi động gói demo (F27, ``infra/offline/start.sh``) chọn đúng dịch vụ: chạy thật tệp lệnh với docker và curl giả.

Chung kết chạy chỉ bộ quy tắc (Vai A, 24/12/2026): gói có kèm mô hình thì mặc định cũng không nạp, không bật và không đòi
cổng của ollama; mô hình chỉ bật khi người vận hành đặt ``CUUNAN_LLM_PROVIDER=ollama``.

AC-F27-13: gói nguyên vẹn thì khởi động được cả khi máy không có Python dùng được; gói lệch một byte, thiếu tệp hay sai mã
ghim ảnh thì dừng, nêu đúng tệp và chưa nạp, chưa bật gì.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
OFFLINE = ROOT / "infra" / "offline"
SH = shutil.which("sh")
BASH = next((p for p in (Path(SH or "x").parent / n for n in ("bash", "bash.exe")) if p.is_file()), None)
pytestmark = pytest.mark.skipif(BASH is None, reason="không có bash cạnh sh trên PATH")

# Kho ảnh giả: $IDS/<tên> là mã ảnh máy đang có, $IDS/<tên>.tar là mã ảnh nằm trong tệp tar của gói.
DOCKER = """#!/usr/bin/env bash
echo "[${COMPOSE_PROFILES:-}] $*" >> "$DOCKER_LOG"
case "$1 $2" in
  "load -q") cp "$IDS/$(basename "$4")" "$IDS/$(basename "$4" .tar)" ;;
  "image inspect") ref="${*: -1}"; ref="${ref##*/}"; cat "$IDS/${ref%%:*}" 2> /dev/null || exit 1 ;;
esac
exit 0
"""
CURL = """#!/usr/bin/env bash
case "$*" in
  *basemap-status*) echo '{"tiles":true,"labels":true}' ;;
  *) echo '{"status":"ok","ledger_valid":true,"mode":"OFFLINE"}' ;;
esac
"""


PYTHONS = {  # hai lệnh python3 và python mà máy demo có trên PATH
    "that": f'#!/usr/bin/env bash\nexec "{Path(sys.executable).as_posix()}" "$@"\n',
    # Lối tắt Microsoft Store trên Windows mới cài: có tệp python3 nhưng không có Python
    "loi-tat-store": "#!/usr/bin/env bash\necho 'Python was not found; run without arguments to install'\nexit 49\n",
    # Lệnh kiểm gói dùng Path.is_junction, chỉ có từ Python 3.12
    "qua-cu": """#!/usr/bin/env bash
case "$*" in *version_info*) echo False ;; *) echo "AttributeError: no attribute 'is_junction'"; exit 1 ;; esac
""",
}
IMAGES = {
    name: "sha256:" + digit * 64
    for name, digit in (("cuunan-api", "a"), ("cuunan-web", "b"), ("ollama", "c"))
}


def _busy(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def _write_manifest(root: Path) -> None:
    """Chạy đúng đoạn ghi manifest.json của build-bundle.sh, để lệnh khởi động đọc bảng kê như gói thật."""
    text = (OFFLINE / "build-bundle.sh").read_text(encoding="utf-8")
    writer = text.split("<< 'PYEOF'\n", 1)[1].split("\nPYEOF\n", 1)[0]
    env = os.environ | {"ROOT": str(root), "RULES_ONLY": "0", "MODEL": "qwen3:1.7b", "PROMPT_VERSION": "thu"}
    env |= {"COMMIT": "abc1234def56", "API_ID": IMAGES["cuunan-api"], "WEB_ID": IMAGES["cuunan-web"]}
    env |= {"OLLAMA_ID": IMAGES["ollama"]}
    subprocess.run([sys.executable, "-X", "utf8", "-"], input=writer, encoding="utf-8", env=env, check=True)


def _write_sums(root: Path) -> None:
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    lines = [
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}\n" for p in files
    ]
    (root / "SHA256SUMS").write_bytes("".join(lines).encode())


@pytest.fixture
def bundle(tmp_path):
    if _busy(8000) or _busy(3000):
        pytest.skip("cổng 8000 hoặc 3000 đang có dịch vụ khác")
    root = tmp_path / "goi"
    copied = ("infra/docker-compose.yml", "tools/check_offline_bundle.py")
    for f in (
        *copied,
        *(f"infra/offline/{n}" for n in ("start.sh", "reset.sh", "demo.env", "compose.offline.yml")),
    ):
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        (root / f).write_bytes((ROOT / f).read_bytes().replace(b"\r\n", b"\n"))
    for f, blob in (
        *((f"images/{name}.tar", name.encode()) for name in IMAGES),
        ("models/ollama-models.tar", b"x"),
        ("web/public/tiles/vn-dak-lak.pmtiles", b"x"),
        ("web/public/basemaps-assets/fonts/a.pbf", b"x"),
        ("data/scenarios/S1/kich-ban.txt", b"x"),
        ("data/cache/llm_cache.json", b'{"k": {"model": "qwen3:1.7b"}}'),
        ("BUNDLE.txt", b"x"),
    ):
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        (root / f).write_bytes(blob)
    _write_manifest(root)
    _write_sums(root)
    ids = tmp_path / "ids"
    ids.mkdir()
    for name, image_id in IMAGES.items():
        (ids / f"{name}.tar").write_bytes(image_id.encode())
    _stub(root, "docker", DOCKER)
    _stub(root, "curl", CURL)
    _python(root, "that")
    return root


def _stub(bundle: Path, name: str, text: str) -> None:
    file = bundle.parent / "bin" / name
    file.parent.mkdir(exist_ok=True)
    file.write_bytes(text.encode())
    file.chmod(0o755)


def _python(bundle: Path, kind: str) -> None:
    for name in ("python3", "python"):
        _stub(bundle, name, PYTHONS[kind])


def _start(bundle: Path, **extra: str) -> tuple[int, str, str]:
    log = bundle.parent / "docker.log"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CUUNAN_", "COMPOSE_"))}
    env |= {
        "PATH": f"{bundle.parent / 'bin'}{os.pathsep}{env['PATH']}",
        "DOCKER_LOG": log.as_posix(),
        "IDS": (bundle.parent / "ids").as_posix(),
        **extra,
    }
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


def _nothing_started(log: str) -> bool:
    return " load " not in log and " up " not in log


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


# ------------------------------------------------------------------ AC-F27-13: toàn vẹn gói
@pytest.mark.parametrize("python", ["loi-tat-store", "qua-cu"])
def test_good_bundle_starts_without_a_working_python(bundle, python):
    _python(bundle, python)
    code, out, log = _start(bundle)
    assert code == 0, out
    assert "SẴN SÀNG" in out
    assert "load -q -i images/cuunan-web.tar" in log


@pytest.mark.parametrize("python", ["that", "loi-tat-store"])
def test_one_changed_byte_stops_and_names_the_file(bundle, python):
    _python(bundle, python)
    (bundle / "images/cuunan-web.tar").write_bytes(b"cuunan-wEb")
    code, out, log = _start(bundle)
    assert code == 1
    assert "Gói hỏng: " in out
    assert "images/cuunan-web.tar. Chép lại từ USB." in out
    assert _nothing_started(log)


@pytest.mark.parametrize("missing", ["images/cuunan-web.tar", "SHA256SUMS", "manifest.json"])
def test_missing_file_is_named_without_python(bundle, missing):
    _python(bundle, "loi-tat-store")
    (bundle / missing).unlink()
    code, out, log = _start(bundle)
    assert code == 1
    assert f"Gói hỏng: {missing}. Chép lại từ USB." in out
    assert _nothing_started(log)


def test_truncated_checksum_list_is_not_trusted(bundle):
    """USB rút sớm: danh sách mã băm chỉ còn vài dòng đầu thì các dòng còn lại vẫn khớp, nhưng ảnh chưa được kiểm."""
    _python(bundle, "loi-tat-store")
    lines = (bundle / "SHA256SUMS").read_bytes().splitlines(keepends=True)
    (bundle / "SHA256SUMS").write_bytes(b"".join(lines[:3]))
    code, out, log = _start(bundle)
    assert code == 1
    assert "Gói hỏng: " in out
    assert _nothing_started(log)


@pytest.mark.parametrize("python", ["that", "loi-tat-store"])
def test_wrong_image_pin_stops(bundle, python):
    _python(bundle, python)
    (bundle.parent / "ids/cuunan-web.tar").write_bytes(b"sha256:" + b"d" * 64)
    code, out, log = _start(bundle)
    assert code == 1
    assert "cuunan-web:latest không khớp bảng kê" in out
    assert " up " not in log


def test_image_without_a_pin_stops(bundle):
    _python(bundle, "loi-tat-store")
    manifest = bundle / "manifest.json"
    manifest.write_text(manifest.read_text(encoding="utf-8").replace('"pinned"', '"ghim"'), encoding="utf-8")
    _write_sums(bundle)
    code, out, log = _start(bundle)
    assert code == 1
    assert "images/cuunan-api.tar" in out
    assert _nothing_started(log)


def test_older_image_on_the_machine_is_replaced_by_the_bundle(bundle):
    """Laptop demo thường còn ảnh cuunan-api:latest của lần dựng trước: phải nạp ảnh của gói, không chạy ảnh cũ."""
    (bundle.parent / "ids/cuunan-api").write_bytes(b"sha256:" + b"e" * 64)
    (bundle.parent / "ids/cuunan-web").write_bytes(IMAGES["cuunan-web"].encode())
    code, out, log = _start(bundle)
    assert code == 0, out
    assert "load -q -i images/cuunan-api.tar" in log
    assert "images/cuunan-web.tar" not in log  # đã đúng mã ghim thì không nạp lại


def test_build_script_checks_python_before_docker(bundle):
    """Máy chuẩn bị chỉ có lối tắt Store: báo ngay, không dựng ảnh nhiều phút rồi mới hỏng ở bước ghi bảng kê."""
    _python(bundle, "loi-tat-store")
    shutil.copy(OFFLINE / "build-bundle.sh", bundle / "infra/offline/build-bundle.sh")
    env = os.environ | {"PATH": f"{bundle.parent / 'bin'}{os.pathsep}{os.environ['PATH']}"}
    env |= {
        "DOCKER_LOG": (bundle.parent / "docker.log").as_posix(),
        "IDS": (bundle.parent / "ids").as_posix(),
    }
    out = subprocess.run(
        [str(BASH), "infra/offline/build-bundle.sh", "--out", "moi", "--rules-only"],
        cwd=bundle,
        env=env,
        capture_output=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert out.returncode == 1
    assert "Cần Python 3.12" in out.stdout
    assert not (bundle.parent / "docker.log").exists()
