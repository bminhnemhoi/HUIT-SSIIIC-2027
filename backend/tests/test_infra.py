"""Hạ tầng Docker (infra/, backend/Dockerfile): những lỗi chỉ lộ ra trên máy mới hoặc khi chạy container.

Kiểm bằng cách đọc file và chạy `sh`/`docker compose config` (không khởi động container, không cần
Docker daemon). Thiếu `sh` hoặc `docker compose` thì các ca tương ứng tự bỏ qua.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
INFRA = ROOT / "infra"
COMPOSE = INFRA / "docker-compose.yml"
DB_GUARD = INFRA / "db" / "require-password.sh"
API_DOCKERFILE = ROOT / "backend" / "Dockerfile"
WEB_DOCKERFILE = ROOT / "web" / "Dockerfile"

# Biến ${VAR:?msg} / ${VAR?msg}: compose nội suy CẢ FILE trước khi lọc profile, nên một biến bắt buộc ở
# dịch vụ thuộc profile tắt vẫn làm hỏng `docker compose up` của bản demo.
_REQUIRED_VAR = re.compile(r"\$\{[A-Za-z_][A-Za-z0-9_]*:?\?")

SH = shutil.which("sh")
needs_sh = pytest.mark.skipif(SH is None, reason="không có sh trên PATH")


def _compose() -> dict:
    return yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))


def _env_without(*names: str) -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k not in names}


def test_compose_requires_no_variable_at_parse_time():
    hits = [
        line.strip()
        for line in COMPOSE.read_text(encoding="utf-8").splitlines()
        if _REQUIRED_VAR.search(line)
    ]
    assert hits == []


def test_pilot_db_password_is_still_checked_when_db_starts():
    db = _compose()["services"]["db"]
    assert db["profiles"] == ["pilot"]
    assert db["environment"]["POSTGRES_PASSWORD"] == "${CUUNAN_DB_PASSWORD:-}"
    dockerfile = (INFRA / "db" / "Dockerfile").read_text(encoding="utf-8")
    assert "require-password.sh" in dockerfile
    assert re.search(r'^CMD \["postgres"\]$', dockerfile, re.M), "ENTRYPOINT mới xóa CMD của ảnh gốc"


@needs_sh
def test_pilot_db_refuses_to_start_without_password():
    env = _env_without("POSTGRES_PASSWORD", "POSTGRES_PASSWORD_FILE")
    out = subprocess.run(
        [SH, str(DB_GUARD), "postgres"],
        env=env,
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=30,
    )
    assert out.returncode == 1
    assert "CUUNAN_DB_PASSWORD" in out.stderr
    assert "infra/.env" in out.stderr


@needs_sh
@pytest.mark.parametrize("var", ["POSTGRES_PASSWORD", "POSTGRES_PASSWORD_FILE"])
def test_pilot_db_hands_over_to_postgres_entrypoint_with_password(tmp_path, var):
    fake = tmp_path / "docker-entrypoint.sh"
    fake.write_text('#!/bin/sh\necho "entrypoint $*"\n', encoding="utf-8", newline="\n")
    fake.chmod(0o755)
    env = _env_without("POSTGRES_PASSWORD", "POSTGRES_PASSWORD_FILE")
    env[var] = "mat-khau-thu"
    env["PATH"] = f"{tmp_path}{os.pathsep}{env.get('PATH', '')}"
    out = subprocess.run(
        [SH, str(DB_GUARD), "postgres", "-c", "max_connections=50"],
        env=env,
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=30,
    )
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "entrypoint postgres -c max_connections=50"


@pytest.fixture(scope="module")
def docker_compose() -> list[str]:
    docker = shutil.which("docker")
    if docker is None:
        pytest.skip("không có docker trên PATH")
    probe = subprocess.run(
        [docker, "compose", "version"], capture_output=True, encoding="utf-8", check=False, timeout=60
    )
    if probe.returncode != 0:
        pytest.skip("không có docker compose")
    return [docker, "compose"]


@pytest.mark.parametrize("profiles", [[], ["web"], ["web", "ollama", "pilot"]])
def test_compose_config_is_valid_on_a_fresh_machine(docker_compose, tmp_path, profiles):
    """Máy mới: chưa có infra/.env, chưa đặt CUUNAN_DB_PASSWORD. `-q` chỉ kiểm, không in cấu hình."""
    empty_env = tmp_path / "empty.env"
    empty_env.write_text("", encoding="utf-8")
    cmd = [*docker_compose, "--env-file", str(empty_env), "-f", str(COMPOSE)]
    for p in profiles:
        cmd += ["--profile", p]
    out = subprocess.run(
        [*cmd, "config", "-q"],
        env=_env_without("CUUNAN_DB_PASSWORD"),
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=120,
    )
    assert out.returncode == 0, out.stderr


def _dockerfile_steps(text: str) -> list[str]:
    """Các lệnh Dockerfile, đã nối dòng tiếp `\\` và bỏ chú thích."""
    lines = [line for line in text.splitlines() if not line.lstrip().startswith("#")]
    return [s.strip() for s in re.sub(r"\\\n", " ", "\n".join(lines)).splitlines() if s.strip()]


def test_api_image_app_user_can_write_llm_cache():
    steps = _dockerfile_steps(API_DOCKERFILE.read_text(encoding="utf-8"))
    cache = next(m.group(1) for s in steps if (m := re.search(r"CUUNAN_LLM_CACHE_PATH=(\S+)", s)))
    cache_dir = str(PurePosixPath(cache).parent)
    user_at = steps.index("USER app")
    data_at = next(i for i, s in enumerate(steps) if s.startswith("COPY data "))
    # chown -R sau khi chép data/: bộ đệm đã làm nóng (data/cache/llm_cache.json) cũng phải ghi được.
    chown_at = [
        i
        for i, s in enumerate(steps)
        if s.startswith("RUN ") and re.search(rf"chown -R app(:\S+)? (\S+ )*{re.escape(cache_dir)}(\s|$)", s)
    ]
    assert chown_at, f"thư mục bộ đệm {cache_dir} chưa thuộc người dùng app"
    assert data_at < chown_at[0] < user_at
    assert any(re.search(rf"mkdir -p (\S+ )*{re.escape(cache_dir)}(\s|$)", steps[i]) for i in chown_at)


def _volume(spec: str) -> tuple[Path, str, str]:
    src, dst, *mode = spec.split(":")
    return (INFRA / src).resolve(), dst, mode[0] if mode else "rw"


def test_web_service_mounts_offline_basemap_read_only():
    volumes = [_volume(v) for v in _compose()["services"]["web"].get("volumes", [])]
    workdir = re.findall(r"^WORKDIR (\S+)$", WEB_DOCKERFILE.read_text(encoding="utf-8"), re.M)[-1]
    for sub in ("tiles", "basemaps-assets"):
        src = (ROOT / "web" / "public" / sub).resolve()
        assert (src, str(PurePosixPath(workdir) / "public" / sub), "ro") in volumes


def test_web_image_still_leaves_basemap_out():
    ignored = (ROOT / "web" / ".dockerignore").read_text(encoding="utf-8").splitlines()
    assert "public/tiles/*.pmtiles" in ignored
    assert "public/basemaps-assets" in ignored
