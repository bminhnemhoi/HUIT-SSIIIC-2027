"""F28 T001, T060: đối chiếu khai báo sử dụng AI (``docs/KHAI-BAO-SU-DUNG-AI.md``) với mã (AC-F28-19, AC-F28-20).

Thiết kế ở ``specs/028-transparency-pack/research.md`` mục R9. Chỉ dùng thư viện chuẩn và ``tomllib``; không cần cài gói,
không gọi mạng. Mỗi bước kiểm là một hàm thuần nhận văn bản khai báo và đường dẫn, để chạy được cả trên repo lẫn trên
mô-đun giả trong thư mục tạm.

- Phụ thuộc trực tiếp (nhóm sản phẩm, nhóm tùy chọn, nhóm ``dev`` của ``backend/pyproject.toml``; ``dependencies`` và
  ``devDependencies`` của ``web/package.json``) có tên ở cột đầu một dòng của mục 4.
- Gói bên thứ ba mà ``backend/src/cuunan`` nhập trực tiếp có dòng ở mục 4, kể cả gói chỉ vào qua gói khác.
- Dòng nói gói "dùng ở" một đường dẫn ``backend/src/…`` thì đường dẫn đó phải nhập gói.
- Mô-đun tạo máy khách mạng hoặc gọi dịch vụ ngoài có đường dẫn ở mục 4.
- Số ca kiểm thử ghi trong khai báo phải kèm commit trên cùng dòng.
"""

from __future__ import annotations

import ast
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DECLARATION = ROOT / "docs" / "KHAI-BAO-SU-DUNG-AI.md"
SRC = ROOT / "backend" / "src" / "cuunan"

# Mô-đun nhập → tên gói phân phối. Khóa dài nhất khớp trước; mô-đun không có ở đây thì tên gói là tên mô-đun cấp đầu.
MODULE_TO_PACKAGE: dict[str, str] = {
    "PIL": "pillow",
    "yaml": "pyyaml",
    "vroom": "pyvroom",
    "sse_starlette": "sse-starlette",
    "pydantic_settings": "pydantic-settings",
    "langchain_core": "langchain-core",
    "langgraph.checkpoint.sqlite": "langgraph-checkpoint-sqlite",
    "opentelemetry": "opentelemetry-api",
    "opentelemetry.sdk": "opentelemetry-sdk",
    "opentelemetry.proto": "opentelemetry-proto",
    "opentelemetry.exporter.otlp.proto.http": "opentelemetry-exporter-otlp-proto-http",
}

# Thư viện gọi mạng và các lời gọi tạo kết nối hoặc gửi yêu cầu. Nhập ``httpx`` chỉ để khai kiểu hay bắt lỗi thì không
# tính là gọi dịch vụ.
NET_LIBRARIES = (
    "httpx",
    "requests",
    "anthropic",
    "openai",
    "urllib.request",
    "http.client",
    "socket",
    "opentelemetry.exporter.otlp.proto.http.trace_exporter",
)
NET_CALLS = frozenset(
    {
        "Client",
        "AsyncClient",
        "Session",
        "get",
        "post",
        "put",
        "patch",
        "delete",
        "head",
        "request",
        "stream",
        "Anthropic",
        "AsyncAnthropic",
        "OpenAI",
        "AsyncOpenAI",
        "urlopen",
        "HTTPConnection",
        "HTTPSConnection",
        "socket",
        "create_connection",
        "OTLPSpanExporter",
    }
)

_TEST_COUNT_RE = re.compile(
    r"(?<![\w.])\d[\d.]*\s+(?:ca kiểm thử|kiểm thử|ca pytest|test đơn vị|tests?|passed)\b", re.IGNORECASE
)
_COMMIT_RE = re.compile(r"(?<![0-9A-Za-z])(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}(?![0-9A-Za-z])")
_SRC_PATH_RE = re.compile(r"backend/src/cuunan(?:/[\w.\-]+)*/?")


def normalise(name: str) -> str:
    """Tên gói theo PEP 503: chữ thường, ``-``, ``_``, ``.`` liền nhau thành một ``-``."""
    return re.sub(r"[-_.]+", "-", name.strip().lower())


def dependency_section(text: str) -> str:
    """Mục 4 (kể cả 4.1) của khai báo, tới tiêu đề cấp 2 kế tiếp."""
    match = re.search(r"^## 4\..*?(?=^## (?!4)|\Z)", text, re.M | re.S)
    return match.group(0) if match else ""


def dependency_rows(text: str) -> list[list[str]]:
    """Các dòng bảng của mục 4, bỏ dòng tiêu đề và dòng kẻ."""
    rows = []
    for line in dependency_section(text).splitlines():
        if not line.startswith("|") or re.match(r"^\|[\s:|-]+\|?$", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] not in ("Phụ thuộc", "Mô hình"):
            rows.append(cells)
    return rows


def row_names(cells: list[str]) -> set[str]:
    """Tên gói ở cột đầu của một dòng: mọi từ dạng tên gói, đã chuẩn hóa."""
    return {normalise(t) for t in re.findall(r"@?[A-Za-z0-9][A-Za-z0-9._/\-]*", cells[0])}


def declared_names(text: str) -> set[str]:
    return set().union(*(row_names(c) for c in dependency_rows(text))) if dependency_rows(text) else set()


def _requirement_name(spec: str) -> str:
    match = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", spec)
    return normalise(match.group(1)) if match else ""


def direct_dependencies(pyproject: Path, package_json: Path) -> dict[str, str]:
    """Tên gói → nhóm, cho mọi phụ thuộc trực tiếp của hai phía."""
    project = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    found: dict[str, str] = {}
    for spec in project.get("project", {}).get("dependencies", []):
        found[_requirement_name(spec)] = "backend sản phẩm"
    for group, specs in project.get("project", {}).get("optional-dependencies", {}).items():
        for spec in specs:
            found.setdefault(_requirement_name(spec), f"backend tùy chọn {group}")
    for group, specs in project.get("dependency-groups", {}).items():
        for spec in specs:
            if isinstance(spec, str):
                found.setdefault(_requirement_name(spec), f"backend nhóm {group}")
    web = json.loads(package_json.read_text(encoding="utf-8"))
    for key, group in (("dependencies", "web sản phẩm"), ("devDependencies", "web dev")):
        for name in web.get(key, {}):
            found.setdefault(normalise(name), group)
    return found


def undeclared_direct_dependencies(text: str, pyproject: Path, package_json: Path) -> list[str]:
    names = declared_names(text)
    return [
        f"KHAI BÁO: phụ thuộc trực tiếp {name} ({group}) chưa có dòng ở mục 4"
        for name, group in sorted(direct_dependencies(pyproject, package_json).items())
        if name and name not in names
    ]


def _imports(path: Path) -> set[str]:
    """Mô-đun bên thứ ba mà tệp (hoặc mọi tệp trong thư mục) nhập, kể cả nhập trong thân hàm."""
    files = sorted(path.rglob("*.py")) if path.is_dir() else [path]
    found: set[str] = set()
    for file in files:
        tree = ast.parse(file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                found.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                found.add(node.module)
    return {
        m for m in found if m.split(".")[0] not in sys.stdlib_module_names and m.split(".")[0] != "cuunan"
    }


def package_of(module: str) -> str:
    parts = module.split(".")
    for end in range(len(parts), 0, -1):
        key = ".".join(parts[:end])
        if key in MODULE_TO_PACKAGE:
            return MODULE_TO_PACKAGE[key]
    return normalise(parts[0])


def undeclared_imports(text: str, src: Path) -> list[str]:
    names = declared_names(text)
    by_package: dict[str, set[str]] = {}
    for file in sorted(src.rglob("*.py")):
        for module in _imports(file):
            by_package.setdefault(package_of(module), set()).add(file.relative_to(src.parent).as_posix())
    return [
        f"KHAI BÁO: gói {pkg} được nhập ở {', '.join(sorted(files)[:3])} nhưng chưa có dòng ở mục 4"
        for pkg, files in sorted(by_package.items())
        if pkg not in names
    ]


def usage_mismatches(text: str, root: Path, lock_names: set[str]) -> list[str]:
    """Dòng khai một gói Python "dùng ở" ``backend/src/…`` mà đường dẫn đó không nhập gói nào của dòng."""
    problems = []
    for cells in dependency_rows(text):
        packages = row_names(cells) & lock_names
        if not packages or len(cells) < 4:
            continue
        for raw in _SRC_PATH_RE.findall(cells[3]):
            path = root / raw.rstrip("/")
            if not path.exists():
                problems.append(f"KHAI BÁO: dòng {cells[0]} ghi dùng ở {raw}, đường dẫn này không có")
                continue
            imported = {package_of(m) for m in _imports(path)}
            if not imported & packages:
                problems.append(f"KHAI BÁO: dòng {cells[0]} ghi dùng ở {raw}, nhưng ở đó không nhập gói này")
    return problems


def outbound_callers(src: Path) -> set[str]:
    """Mô-đun (``backend/src/cuunan/…``) tạo máy khách mạng, gửi yêu cầu, hoặc kế thừa lớp máy khách của một thư
    viện gọi mạng."""
    found = set()
    for file in sorted(src.rglob("*.py")):
        tree = ast.parse(file.read_text(encoding="utf-8"))
        modules: dict[str, str] = {}  # tên cục bộ → thư viện
        members: dict[str, str] = {}  # tên cục bộ của thành phần nhập từ thư viện → tên gốc
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in NET_LIBRARIES:
                        modules[alias.asname or alias.name.split(".")[0]] = alias.name
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module in NET_LIBRARIES:
                for alias in node.names:
                    members[alias.asname or alias.name] = alias.name
        targets = [n.func for n in ast.walk(tree) if isinstance(n, ast.Call)]
        targets += [base for n in ast.walk(tree) if isinstance(n, ast.ClassDef) for base in n.bases]
        for func in targets:
            while isinstance(func, ast.Attribute) and isinstance(func.value, ast.Attribute):
                func = func.value
            if (
                isinstance(func, ast.Attribute)
                and isinstance(func.value, ast.Name)
                and func.value.id in modules
                and func.attr in NET_CALLS
            ) or (isinstance(func, ast.Name) and members.get(func.id) in NET_CALLS):
                found.add(f"backend/src/{file.relative_to(src.parent).as_posix()}")
                break
    return found


def undeclared_outbound(text: str, src: Path) -> list[str]:
    section = dependency_section(text)
    return [
        f"KHAI BÁO: mô-đun {module} gọi dịch vụ ngoài nhưng mục 4 không có đường dẫn này"
        for module in sorted(outbound_callers(src))
        if module not in section
    ]


def untied_test_counts(text: str) -> list[str]:
    problems = []
    for number, line in enumerate(text.splitlines(), start=1):
        counts = [m.group(0) for m in _TEST_COUNT_RE.finditer(line)]
        if counts and not _COMMIT_RE.search(line):
            problems.append(f"KHAI BÁO dòng {number}: số ca kiểm thử {counts[0]!r} không kèm commit")
    return problems


def _lock_names() -> set[str]:
    lock = tomllib.loads((ROOT / "backend" / "uv.lock").read_text(encoding="utf-8"))
    return {normalise(p["name"]) for p in lock.get("package", [])}


def _declaration() -> str:
    return DECLARATION.read_text(encoding="utf-8")


# ------------------------------------------------------------------------------------------------- trên repo


def test_direct_dependencies_are_declared() -> None:
    problems = undeclared_direct_dependencies(
        _declaration(), ROOT / "backend" / "pyproject.toml", ROOT / "web" / "package.json"
    )
    assert problems == []


def test_imported_packages_are_declared() -> None:
    assert undeclared_imports(_declaration(), SRC) == []


# Nhập trực tiếp nhưng vào qua gói khác: gói cha nêu ở dòng "gián tiếp" của mục 4. Thêm gói ở đây phải có lý do.
VIA_ANOTHER_PACKAGE = {
    "geographiclib",
    "langchain-core",
    "langsmith",
    "opentelemetry-api",
    "opentelemetry-proto",
    "requests",
    "starlette",
    "zstandard",
}


def test_direct_imports_are_listed_in_pyproject() -> None:
    """Gói mã nhập trực tiếp phải nằm trong ``pyproject.toml``: gói cha bỏ nó đi thì mã không hỏng bất ngờ."""
    listed = direct_dependencies(ROOT / "backend" / "pyproject.toml", ROOT / "web" / "package.json")
    imported = {package_of(m) for m in _imports(SRC)}
    assert imported - set(listed) == VIA_ANOTHER_PACKAGE


def test_declared_license_matches_dependency_table() -> None:
    """Giấy phép ghi ở mục 4 phải là giấy phép của bản trong tệp khóa (bảng ``phu-thuoc.json`` sinh tự động)."""
    rows = json.loads((ROOT / "docs" / "minh-bach" / "phu-thuoc.json").read_text(encoding="utf-8"))["dong"]
    spdx = {normalise(r["ten"]): r["spdx"] for r in rows if r["he_sinh_thai"] == "python"}
    problems = []
    checked = 0
    for cells in dependency_rows(_declaration()):
        for name in row_names([cells[0].split("(")[0], *cells[1:]]) & set(spdx):
            if cells[2].startswith("Theo điều khoản"):  # dòng của dịch vụ, không phải của gói
                continue
            checked += 1
            if spdx[name].split(" ")[0] not in cells[2]:
                problems.append(f"{name}: khai {cells[2]!r}, bản trong tệp khóa là {spdx[name]}")
    assert problems == []
    assert checked >= 20


def test_declared_usage_matches_imports() -> None:
    assert usage_mismatches(_declaration(), ROOT, _lock_names()) == []


def test_outbound_services_declared() -> None:
    assert undeclared_outbound(_declaration(), SRC) == []


def test_test_count_tied_to_commit() -> None:
    assert untied_test_counts(_declaration()) == []


# ---------------------------------------------------------------------------------------- trên tệp giả

_FAKE_DECLARATION = """# Khai báo

## 2. Mã nguồn

| Ngày | Công cụ | Phần việc |
|---|---|---|
| 01/01/2027 | Công cụ | 12 ca kiểm thử xanh |
| 02/01/2027 | Công cụ | 7 passed ở `a1b2c3d` |

## 4. Phụ thuộc và giấy phép

| Phụ thuộc | Phiên bản | Giấy phép | Dùng ở đâu | Lý do chọn |
|---|---|---|---|---|
| httpx | 1 | BSD-3-Clause | `backend/src/cuunan/goi/khai.py` | gọi dịch vụ |
| numpy | 2 | BSD-3-Clause | `backend/src/cuunan/goi/khai.py` | sai chỗ dùng |
| `@scope/web-lib` | 1 | MIT | `web/` | giao diện |

## 5. Công trình tham khảo
"""


def _fake_tree(tmp_path: Path) -> Path:
    src = tmp_path / "backend" / "src" / "cuunan"
    (src / "goi").mkdir(parents=True)
    (src / "goi" / "khai.py").write_text("import httpx\n\nCLIENT = httpx.Client()\n", encoding="utf-8")
    (src / "goi" / "an.py").write_text(
        "from requests import Session\nimport yaml\n\n\ndef send():\n    return Session()\n", encoding="utf-8"
    )
    (src / "goi" / "lop.py").write_text(
        "def build():\n    from requests import Session\n\n    class Own(Session):\n        pass\n\n    return Own\n",
        encoding="utf-8",
    )
    (src / "goi" / "kieu.py").write_text(
        "import httpx\n\n\ndef is_http(e):\n    return isinstance(e, httpx.HTTPStatusError)\n",
        encoding="utf-8",
    )
    (tmp_path / "backend" / "pyproject.toml").write_text(
        '[project]\nname = "x"\ndependencies = ["httpx>=0.27", "uvicorn[standard]>=0.32"]\n'
        '[project.optional-dependencies]\ncloud = ["anthropic>=0.60"]\n'
        '[dependency-groups]\ndev = ["pytest>=8"]\n',
        encoding="utf-8",
    )
    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "package.json").write_text(
        json.dumps({"dependencies": {"@scope/web-lib": "1"}, "devDependencies": {"@types/node": "1"}}),
        encoding="utf-8",
    )
    return src


def test_fake_tree_direct_dependencies_flagged(tmp_path: Path) -> None:
    _fake_tree(tmp_path)
    problems = undeclared_direct_dependencies(
        _FAKE_DECLARATION, tmp_path / "backend" / "pyproject.toml", tmp_path / "web" / "package.json"
    )
    missing = {re.search(r"trực tiếp (\S+)", p).group(1) for p in problems}  # type: ignore[union-attr]
    assert missing == {"uvicorn", "anthropic", "pytest", "@types/node"}


def test_fake_tree_imports_flagged(tmp_path: Path) -> None:
    problems = undeclared_imports(_FAKE_DECLARATION, _fake_tree(tmp_path))
    assert [p.split()[3] for p in problems] == ["pyyaml", "requests"]


def test_fake_tree_usage_mismatch_flagged(tmp_path: Path) -> None:
    _fake_tree(tmp_path)
    problems = usage_mismatches(_FAKE_DECLARATION, tmp_path, {"httpx", "numpy"})
    assert len(problems) == 1
    assert "numpy" in problems[0]


def test_fake_tree_outbound_module_flagged(tmp_path: Path) -> None:
    src = _fake_tree(tmp_path)
    assert outbound_callers(src) == {
        "backend/src/cuunan/goi/khai.py",
        "backend/src/cuunan/goi/an.py",
        "backend/src/cuunan/goi/lop.py",
    }
    problems = undeclared_outbound(_FAKE_DECLARATION, src)
    assert [p.split()[3] for p in problems] == [
        "backend/src/cuunan/goi/an.py",
        "backend/src/cuunan/goi/lop.py",
    ]


def test_fake_declaration_test_count_without_commit_flagged() -> None:
    problems = untied_test_counts(_FAKE_DECLARATION)
    assert len(problems) == 1
    assert "12 ca kiểm thử" in problems[0]
