"""Cấu hình đóng gói và CI (F27): đọc YAML và Dockerfile, không dựng hay chạy container nào.

- AC-F27-04: lệnh khởi động mặc định không đòi bí mật; CSDL thí điểm nằm ở tệp riêng; mọi cổng chỉ mở trên 127.0.0.1.
- AC-F27-01: không ảnh nào thẻ ``latest`` hay thiếu thẻ (gói ngoại tuyến phải tái lập được).
- AC-F27-05: ảnh API ghi bộ đệm LLM vào vùng ghi được ``/state/cache``, hạt chỉ đọc ở ``/data/cache``.
- AC-F27-06: bàn trực phục vụ nền bản đồ và phông từ thư mục của gói, gắn chỉ đọc.
- AC-F27-10: bước quét bí mật dùng cấu hình của kho (luật mặc định cộng luật khóa Goong), không bị ghi đè.
- AC-F27-09: danh sách bước CI bắt buộc nằm trong kho và khớp tên job của ``ci.yml``.

Các ca cần ``docker compose`` (chỉ chạy ``config``, không cần Docker daemon) tự bỏ qua khi máy không có.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path, PurePosixPath

import pytest
import yaml

from cuunan.extraction.llm import _this_machine

ROOT = Path(__file__).resolve().parents[2]
INFRA = ROOT / "infra"
COMPOSE = INFRA / "docker-compose.yml"
PILOT = INFRA / "docker-compose.pilot.yml"
DEMO_ENV = INFRA / "offline" / "demo.env"
API_DOCKERFILE = ROOT / "backend" / "Dockerfile"
WEB_DOCKERFILE = ROOT / "web" / "Dockerfile"
DOCKERFILES = [API_DOCKERFILE, WEB_DOCKERFILE, INFRA / "db" / "Dockerfile"]
CI = ROOT / ".github" / "workflows" / "ci.yml"
GITLEAKS = ROOT / ".gitleaks.toml"
REQUIRED_CHECKS = ROOT / ".github" / "required-checks.txt"
RULESET = ROOT / ".github" / "ruleset-bao-ve-nhanh.json"
# contracts/ci-required-checks.md của F27: bốn job GĐ0 (T022), ba job GĐ1 (T054)
REQUIRED_JOBS = ("backend", "licenses", "web", "secrets", "eval", "e2e", "specs")


def _yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _services(path: Path) -> dict[str, dict]:
    return _yaml(path)["services"]


def _dockerfile_steps(text: str) -> list[str]:
    """Các lệnh Dockerfile, đã nối dòng tiếp ``\\`` và bỏ chú thích."""
    lines = [line for line in text.splitlines() if not line.lstrip().startswith("#")]
    return [s.strip() for s in re.sub(r"\\\n", " ", "\n".join(lines)).splitlines() if s.strip()]


def _clean_env(**extra: str) -> dict[str, str]:
    """Môi trường không có biến CUUNAN_* hay COMPOSE_* của máy chạy kiểm thử (biến môi trường đè --env-file)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CUUNAN_", "COMPOSE_"))}
    return {**env, **extra}


# ------------------------------------------------------------------ AC-F27-04: không bí mật, chỉ loopback
def test_default_start_needs_no_secret():
    text = COMPOSE.read_text(encoding="utf-8")
    # ${VAR:?msg} / ${VAR?msg}: compose nội suy CẢ TỆP trước khi lọc profile, nên một biến bắt buộc ở bất kỳ dịch vụ nào
    # cũng làm hỏng lệnh demo mặc định.
    assert re.findall(r"\$\{[A-Za-z_][A-Za-z0-9_]*:?\?", text) == []
    assert "db" not in _services(COMPOSE)  # CSDL thí điểm ở docker-compose.pilot.yml
    assert "pgdata" not in (_yaml(COMPOSE).get("volumes") or {})
    # Ở tệp thí điểm thì CSDL đòi mật khẩu ngay lúc đọc tệp, với lời nhắc tiếng Việt nêu đúng biến.
    db = _services(PILOT)["db"]
    assert db["profiles"] == ["pilot"]
    password = db["environment"]["POSTGRES_PASSWORD"]
    assert re.fullmatch(r"\$\{CUUNAN_DB_PASSWORD:\?.*CUUNAN_DB_PASSWORD.*infra/\.env.*\}", password)
    assert "pgdata" in _yaml(PILOT)["volumes"]
    assert (
        _yaml(PILOT)["name"] == _yaml(COMPOSE)["name"]
    )  # cùng dự án: vùng lưu pgdata cũ vẫn là cuunan_pgdata


@pytest.mark.parametrize("compose", [COMPOSE, PILOT], ids=lambda p: p.name)
def test_ports_bound_to_loopback(compose):
    ports = [(name, str(p)) for name, svc in _services(compose).items() for p in svc.get("ports", [])]
    assert ports, "không có cổng nào để kiểm"
    assert [p for p in ports if not p[1].startswith("127.0.0.1:")] == []


def test_demo_env_is_offline_and_has_no_secret():
    pairs = [
        line.split("=", 1)
        for line in DEMO_ENV.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    env = dict(pairs)
    assert len(env) == len(pairs), "biến lặp lại"
    assert not [k for k in env if re.search(r"KEY|TOKEN|SECRET|PASSWORD", k)]
    assert env["CUUNAN_MODE"] == "OFFLINE"
    assert env["CUUNAN_LLM_PROVIDER"] == "none"  # Chung kết không bật mô hình ngôn ngữ (Vai A, 24/12/2026)
    assert env["CUUNAN_SECOND_READER"] == "true"  # Vai A, 25/12/2026
    assert "${CUUNAN_SECOND_READER:-false}" in COMPOSE.read_text(encoding="utf-8")  # biến tới được máy chủ
    assert env["CUUNAN_ROUTER"] in {"none", "local"}  # không bao giờ cần dịch vụ định tuyến riêng
    assert "${CUUNAN_ROUTER:-none}" in COMPOSE.read_text(encoding="utf-8")
    assert _this_machine(env["CUUNAN_OLLAMA_URL"])  # OFFLINE chỉ gọi mô hình trên chính máy này
    assert env["CUUNAN_OLLAMA_URL"] == "http://ollama:11434"  # tên dịch vụ trong vùng chứa
    profiles = env["COMPOSE_PROFILES"].split(",")
    assert set(profiles) == {"web"}
    assert set(profiles) <= {p for svc in _services(COMPOSE).values() for p in svc.get("profiles", [])}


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


def _compose_config(docker_compose, env_file: Path, *args: str, env: dict[str, str] | None = None):
    return subprocess.run(
        [*docker_compose, "--env-file", str(env_file), *args],
        env=env if env is not None else _clean_env(),
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=120,
    )


def test_pilot_db_needs_password_only_when_its_file_is_used(docker_compose, tmp_path):
    empty = tmp_path / "empty.env"
    empty.write_text("", encoding="utf-8")
    both = ["-f", str(COMPOSE), "-f", str(PILOT), "--profile", "pilot", "config", "-q"]
    refused = _compose_config(docker_compose, empty, *both)
    assert refused.returncode != 0
    assert "CUUNAN_DB_PASSWORD" in refused.stderr
    assert "infra/.env" in refused.stderr
    env = _clean_env(CUUNAN_DB_PASSWORD="mat-khau-thu")
    assert _compose_config(docker_compose, empty, *both, env=env).returncode == 0
    # Lệnh mặc định (không thêm tệp thí điểm) không đòi gì, kể cả khi bật mọi profile.
    plain = _compose_config(docker_compose, empty, "-f", str(COMPOSE), "--profile", "pilot", "config", "-q")
    assert plain.returncode == 0, plain.stderr


@pytest.mark.parametrize(
    ("shell", "provider", "running"),
    [
        ({}, "none", {"api", "web"}),
        (
            {"CUUNAN_LLM_PROVIDER": "ollama", "COMPOSE_PROFILES": "web,ollama"},
            "ollama",
            {"api", "web", "ollama"},
        ),
    ],
    ids=["chung-ket", "trinh-dien-mo-hinh"],
)
def test_demo_env_starts_rules_only_and_model_on_request(docker_compose, shell, provider, running):
    env = _clean_env(**shell)
    out = _compose_config(docker_compose, DEMO_ENV, "-f", str(COMPOSE), "config", "--format", "json", env=env)
    assert out.returncode == 0, out.stderr
    services = json.loads(out.stdout)["services"]
    assert set(services) == running
    api = services["api"]["environment"]
    assert (api["CUUNAN_MODE"], api["CUUNAN_LLM_PROVIDER"]) == ("OFFLINE", provider)
    assert api["CUUNAN_OLLAMA_URL"] == "http://ollama:11434"


# ------------------------------------------------------------------ AC-F27-01: ảnh ghim thẻ
def _image_refs() -> list[tuple[str, str]]:
    refs: list[tuple[str, str]] = []
    for compose in (COMPOSE, PILOT):
        refs += [(f"{compose.name}:{n}", s["image"]) for n, s in _services(compose).items() if "image" in s]
    for df in DOCKERFILES:
        text = df.read_text(encoding="utf-8")
        args = dict(re.findall(r"^ARG (\w+)=(\S+)$", text, re.M))
        stages = {s.lower() for s in re.findall(r"^FROM \S+ AS (\S+)$", text, re.M | re.I)}
        found = re.findall(r"^FROM (\S+)", text, re.M) + re.findall(r"--from=(\S+)", text)
        for raw in found:
            ref = re.sub(
                r"\$\{(\w+)\}|\$(\w+)", lambda m, a=args: a.get(m.group(1) or m.group(2), m.group(0)), raw
            )
            if ref.lower() not in stages and ref != "scratch":
                refs.append((df.relative_to(ROOT).as_posix(), ref))
    return refs


def _tag(ref: str) -> str | None:
    if "@sha256:" in ref:
        return "digest"
    last = ref.rsplit("/", 1)[-1]
    return last.split(":", 1)[1] if ":" in last else None


def test_images_pinned():
    refs = _image_refs()
    assert any(ref.startswith("ollama/ollama") for _, ref in refs)
    assert len(refs) >= 5  # ollama, python, uv, node, postgis: bộ đọc không bỏ sót dòng FROM nào
    unpinned = [(where, ref) for where, ref in refs if _tag(ref) in (None, "latest") or "$" in ref]
    assert unpinned == []


def _syntax_refs() -> list[tuple[str, str]]:
    """Ảnh bộ dựng ở dòng ``# syntax=`` đầu Dockerfile."""
    found = ((df, re.search(r"^# syntax=(\S+)", df.read_text(encoding="utf-8"), re.M)) for df in DOCKERFILES)
    return [(df.relative_to(ROOT).as_posix(), syntax[1]) for df, syntax in found if syntax]


def test_images_pinned_by_digest():
    refs = _image_refs() + _syntax_refs()
    unpinned = [(where, ref) for where, ref in refs if not re.search(r"@sha256:[0-9a-f]{64}$", ref)]
    assert unpinned == []


def test_image_license_table_complete():
    readme = (INFRA / "README.md").read_text(encoding="utf-8")
    refs = {ref.partition("@")[0] for _, ref in _image_refs()}
    assert {ref for ref in refs if f"| `{ref}` |" not in readme} == set()


def test_image_license_review_is_complete():
    """T045: mỗi ảnh có nhóm theo ADR-0007 và ô duyệt; ô duyệt chỉ là đang chờ hoặc vai kèm ngày."""
    readme = (INFRA / "README.md").read_text(encoding="utf-8")
    review = readme.split("### Bảng duyệt (F27 T045)", 1)[1].split("\n#", 1)[0]
    rows = [
        [cell.strip() for cell in line.strip("|").split("|")] for line in review.splitlines() if "| `" in line
    ]
    refs = {ref.partition("@")[0] for _, ref in _image_refs() + _syntax_refs()}
    refs |= {
        s["image"].partition("@")[0] for s in _services(INFRA / "docker-compose.observability.yml").values()
    }
    assert {row[0].strip("`") for row in rows} == refs
    for name, group, _where, _note, approval in rows:
        assert group in {"Cho phép", "Cần duyệt riêng", "Ngoại lệ GPL"}, name
        assert re.fullmatch(r"Chờ Vai A|Vai A, \d{2}/\d{2}/\d{4}", approval), name
        # GPL chỉ được là PostGIS, dịch vụ CSDL riêng (ADR-0007).
        assert group != "Ngoại lệ GPL" or name == "`pgvector/pgvector:pg17`"


def test_observability_profile_local_and_licensed():
    services = _services(INFRA / "docker-compose.observability.yml")
    readme = (INFRA / "README.md").read_text(encoding="utf-8")
    for service in services.values():
        assert service["profiles"] == ["observability"]
        assert service.get("network_mode") != "host"
        assert all(str(port).startswith("127.0.0.1:") for port in service.get("ports", ()))
        image, separator, digest = service["image"].partition("@")
        assert separator
        assert re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
        assert "minio" not in image
        assert not re.search(r"(?:^|/)redis:8", image)
        assert f"| `{image}` |" in readme
    assert any(service["image"].startswith("valkey/valkey:") for service in services.values())
    assert any(service["image"].startswith("chrislusf/seaweedfs:") for service in services.values())


# ------------------------------------------------------------------ AC-F27-05: bộ đệm ở vùng ghi được
def test_api_cache_in_writable_state():
    steps = _dockerfile_steps(API_DOCKERFILE.read_text(encoding="utf-8"))
    env = dict(re.findall(r"\b(CUUNAN_[A-Z_]+)=(\S+)", " ".join(s for s in steps if s.startswith("ENV "))))
    assert env["CUUNAN_STATE_DIR"] == "/state"
    assert PurePosixPath(env["CUUNAN_LLM_CACHE_PATH"]) == PurePosixPath("/state/cache/llm_cache.json")
    assert env["CUUNAN_LLM_CACHE_SEED_PATH"] == "/data/cache/llm_cache.json"
    # /data (kể cả bộ đệm hạt) thuộc root, chỉ đọc: không bước nào trao nó cho người dùng app.
    assert [s for s in steps if re.search(r"chown\b.*\s/data(/|\s|$)", s)] == []
    # Vùng lưu của compose gắn đúng thư mục trạng thái, nên bộ đệm còn sau khi tạo lại container.
    assert any(str(v).endswith(":/state") for v in _services(COMPOSE)["api"]["volumes"])


# ------------------------------------------------------------------ AC-F27-06: nền bản đồ từ gói
def test_web_serves_basemap_from_bundle():
    def volume(spec: str) -> tuple[Path, str, str]:
        src, dst, *mode = spec.split(":")
        return (INFRA / src).resolve(), dst, mode[0] if mode else "rw"

    volumes = [volume(v) for v in _services(COMPOSE)["web"].get("volumes", [])]
    workdir = re.findall(r"^WORKDIR (\S+)$", WEB_DOCKERFILE.read_text(encoding="utf-8"), re.M)[-1]
    for sub in ("tiles", "basemaps-assets"):
        src = (ROOT / "web" / "public" / sub).resolve()
        assert (src, str(PurePosixPath(workdir) / "public" / sub), "ro") in volumes


# ------------------------------------------------------------------ AC-F27-09: bước CI bắt buộc
def _required_checks() -> list[str]:
    lines = (line.strip() for line in REQUIRED_CHECKS.read_text(encoding="utf-8").splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def test_required_checks_match_ci_jobs():
    jobs = _yaml(CI)["jobs"]
    names = [job.get("name", job_id) for job_id, job in jobs.items()]
    lines = _required_checks()
    assert len(lines) == len(set(lines)), "tên lặp lại"
    assert [line for line in lines if names.count(line) != 1] == []  # mỗi dòng khớp đúng một job
    assert {jobs[j]["name"] for j in REQUIRED_JOBS} == set(lines)
    # Việc chia theo ma trận sinh ra nhiều tên trên GitHub, tên ghi trong tệp sẽ không bao giờ có kết quả và PR kẹt mãi.
    assert [j for j in REQUIRED_JOBS if "strategy" in jobs[j]] == []


def test_required_gate_jobs_turn_red_with_their_parts():
    """``backend`` và ``e2e`` gộp các phần: luôn chạy (GitHub coi việc bị bỏ qua là đạt) và đỏ khi một phần không đạt."""
    jobs = _yaml(CI)["jobs"]
    gates = {j: jobs[j] for j in REQUIRED_JOBS if "needs" in jobs[j]}
    assert set(gates) == {"backend", "e2e"}
    for job in gates.values():
        assert job["if"] == "${{ !cancelled() }}"
        for need in job["needs"]:
            assert f'[ "${{{{ needs.{need}.result }}}}" = success ]' in job["steps"][0]["run"]


def test_required_jobs_always_report_a_real_result():
    """Bước bắt buộc phải luôn có kết quả thật.

    Workflow lọc theo nhánh hay đường dẫn thì bước chờ mãi và PR kẹt. Job bị bỏ qua thì ngược lại: GitHub coi là đạt.
    """
    workflow = _yaml(CI)
    assert workflow[True]["pull_request"] is None  # YAML 1.1 đọc khóa ``on`` thành True
    for job_id in REQUIRED_JOBS:
        job = workflow["jobs"][job_id]
        condition = str(job.get("if", "")).replace(" ", "")
        assert condition in {"", "${{!cancelled()}}", "${{always()}}"}, job_id
        assert condition or "needs" not in job, f"{job_id}: bị bỏ qua khi job đứng trước đỏ"
        assert "continue-on-error" not in json.dumps(job), job_id
        assert "${{" not in job["name"], f"{job_id}: tên theo ma trận không khớp ngữ cảnh nào"


def test_ruleset_requires_the_listed_checks():
    """Tệp Vai A nhập vào GitHub phải đòi đúng các bước trong required-checks.txt (AC-F27-09)."""
    ruleset = json.loads(RULESET.read_text(encoding="utf-8"))
    assert (ruleset["target"], ruleset["enforcement"]) == ("branch", "active")
    assert ruleset["conditions"]["ref_name"] == {
        "include": ["refs/heads/feat/khung-du-an", "refs/heads/main"],
        "exclude": [],
    }
    rules = {rule["type"]: rule.get("parameters", {}) for rule in ruleset["rules"]}
    assert set(rules) == {"pull_request", "required_status_checks", "non_fast_forward", "deletion"}
    checks = rules["required_status_checks"]["required_status_checks"]
    assert [c["context"] for c in checks] == _required_checks()
    assert {c["integration_id"] for c in checks} == {15368}  # chỉ nhận kết quả do GitHub Actions gửi
    assert rules["pull_request"]["required_approving_review_count"] == 1
    # Đẩy thêm mã sau khi duyệt thì phải duyệt lại, và người đẩy cuối không tự duyệt được phần mình đẩy.
    assert rules["pull_request"]["dismiss_stale_reviews_on_push"] is True
    assert rules["pull_request"]["require_last_push_approval"] is True
    # CODEOWNERS chỉ có một người, nên đòi chủ mã duyệt thì PR của chính người đó không ai duyệt được.
    assert rules["pull_request"]["require_code_owner_review"] is False
    # Quản trị kho (vai trò 5) chỉ vượt được qua PR, không đẩy thẳng.
    assert ruleset["bypass_actors"] == [
        {"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "pull_request"}
    ]


def test_e2e_job_turns_red_when_tests_are_skipped(tmp_path):
    """AC-F27-17: máy chủ giả không lên thì mọi ca tự bỏ qua; job phải đỏ thay vì xanh vì không chạy gì."""
    job = _yaml(CI)["jobs"]["e2e-parts"]
    guard = next(step for step in job["steps"] if "report-skips.mjs" in step.get("run", ""))
    assert guard["if"].replace(" ", "") == "${{!cancelled()}}"
    node = shutil.which("node")
    if node is None:
        pytest.skip("không có node trên PATH")

    def exit_code(*statuses: str) -> int:
        report = tmp_path / "results.json"
        specs = [{"tests": [{"status": status}]} for status in statuses]
        report.write_text(json.dumps({"suites": [{"suites": [{"specs": specs}]}]}), encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_STEP_SUMMARY"}
        command = [node, str(ROOT / "web" / "e2e" / "report-skips.mjs"), str(report)]
        return subprocess.run(command, env=env, capture_output=True, check=False).returncode

    assert exit_code("expected", "expected") == 0
    assert exit_code("skipped", "skipped") == 1
    assert exit_code("expected", "skipped") == 1


# ------------------------------------------------------------------ AC-F27-10: quét bí mật
def _fake_goong_line() -> str:
    """Dòng có khóa giả đúng dạng thật; ghép lúc chạy để chính bước quét của kho không báo động tệp này."""
    return "CUUNAN_GOONG_" + "API_KEY=" + hashlib.sha256(b"khoa gia").hexdigest()[:40]


def test_secret_scan_uses_repo_config():
    config = tomllib.loads(GITLEAKS.read_text(encoding="utf-8"))
    assert config["extend"] == {"useDefault": True}  # giữ mọi luật mặc định, không tắt luật nào
    rules = {rule["id"]: rule for rule in config["rules"]}
    assert re.search(rules["goong-api-key-env"]["regex"], _fake_goong_line())
    # Chỉ miễn đúng khóa giả của kiểm thử; miễn theo đường dẫn thì khóa thật dán vào env.example sẽ lọt.
    assert [set(a) for a in config["allowlists"]] == [{"description", "regexes"}]
    job = _yaml(CI)["jobs"]["secrets"]
    checkout, scan = job["steps"]
    assert checkout["with"] == {"fetch-depth": 0}  # quét cả lịch sử, lấy mã về đúng gốc nơi có .gitleaks.toml
    assert "defaults" not in job
    assert "working-directory" not in scan
    command = next(line for line in scan["run"].splitlines() if '/gitleaks" ' in line)
    assert command.split()[1:3] == ["git", "."]
    text = json.dumps([job, _yaml(CI).get("env")])
    assert not re.search(
        r"--config|\s-c\s|GITLEAKS_CONFIG|--exit-code|--baseline-path|continue-on-error", text
    )


def test_goong_key_in_env_example_turns_the_scan_red(tmp_path):
    """Đúng lệnh và cấu hình của bước CI, chạy trên một kho tạm có khóa giả đúng dạng thật trong backend/env.example."""
    gitleaks = shutil.which("gitleaks")
    if gitleaks is None:
        pytest.skip("không có gitleaks trên PATH")
    shutil.copy(GITLEAKS, tmp_path)
    example = tmp_path / "backend" / "env.example"
    example.parent.mkdir()
    report = tmp_path.parent / "gitleaks.json"
    git = ["git", "-C", str(tmp_path), "-c", "user.name=thu", "-c", "user.email=thu@example.invalid"]
    subprocess.run([*git, "init", "-q"], check=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("GITLEAKS_")}
    codes = []
    for text in ("CUUNAN_GOONG_API_KEY=\n", _fake_goong_line() + "\n"):
        example.write_text(text, encoding="utf-8")
        subprocess.run([*git, "add", "."], check=True)
        subprocess.run([*git, "commit", "-q", "--no-verify", "-m", "thu"], check=True)
        scan = [gitleaks, "git", ".", "--redact", "--report-path", str(report)]
        codes.append(subprocess.run(scan, cwd=tmp_path, env=env, capture_output=True, check=False).returncode)
    assert codes == [0, 1]
    found = json.loads(report.read_text(encoding="utf-8"))
    assert {(f["RuleID"], f["File"]) for f in found} == {("goong-api-key-env", "backend/env.example")}


# ------------------------------------------------------------------ AC-F27-02: lệnh lỗi thì bước CI đỏ
# GitHub chạy ``shell: bash`` ghi rõ bằng ``bash --noprofile --norc -eo pipefail {0}``. Không ghi ``shell`` thì trên
# ubuntu là ``bash -e {0}``: KHÔNG có pipefail, nên ``lệnh_lỗi | tee tệp`` vẫn xanh (lỗi của bước phát lại S1 trước #54).
_PIPEFAIL_SHELLS = {"bash"}
_PIPE = re.compile(r"(?<!\|)\|(?!\|)")  # một dấu ``|``; ``||`` là "hoặc", không phải đường ống


def _effective_shell(workflow: dict, job: dict, step: dict) -> str | None:
    for scope in (step, job.get("defaults", {}).get("run", {}), workflow.get("defaults", {}).get("run", {})):
        if "shell" in scope:
            return scope["shell"]
    return None


def _has_pipe(script: str) -> bool:
    """Có đường ống ở dòng lệnh nào không (bỏ chú thích và chuỗi trong nháy, để ``"a|b"`` không bị tính)."""
    for line in script.splitlines():
        code = re.sub(r"'[^']*'|\"[^\"]*\"", "", line.split(" #", 1)[0])
        if not code.lstrip().startswith("#") and _PIPE.search(code):
            return True
    return False


def test_has_pipe_detection():
    assert _has_pipe("a | tee b")
    assert _has_pipe("curl -sSfL x \\\n  | tar -xz")
    assert not _has_pipe("a || b")
    assert not _has_pipe('grep "a|b" c')
    assert not _has_pipe("echo hi  # a | b")


def test_ci_pipelines_fail_on_first_error():
    """Mọi bước ``run`` có đường ống phải lấy mã thoát lỗi của mọi lệnh: ``shell: bash`` hoặc ``set -o pipefail``."""
    workflow = _yaml(CI)
    offenders = []
    for job_id, job in workflow["jobs"].items():
        for i, step in enumerate(job.get("steps", [])):
            script = step.get("run")
            if not script or not _has_pipe(script):
                continue
            if _effective_shell(workflow, job, step) in _PIPEFAIL_SHELLS or re.search(
                r"set -\w*o pipefail", script
            ):
                continue
            offenders.append(f"{job_id}: bước {i} ({step.get('name', script.splitlines()[0])})")
    assert offenders == [], "bước có đường ống nhưng thiếu pipefail"


def test_pilot_db_job_runs_the_live_schema_suite():
    steps = _yaml(CI)["jobs"]["pilot-db-schema"]["steps"]
    startup = next(step["run"] for step in steps if "infra/db" in step.get("run", ""))
    assert "openssl rand" in startup
    assert "127.0.0.1::5432" in startup
    assert "CUUNAN_TEST_DB_URL" in startup
    suite = next(step["run"] for step in steps if "test_f27_pilot_db.py" in step.get("run", ""))
    assert "CUUNAN_TEST_DB_URL" in suite
