"""Gói minh bạch (F28): sinh và kiểm các tệp của ``docs/minh-bach/`` từ tệp khóa, nhật ký và mã, không cần mạng.

Hợp đồng: ``specs/028-transparency-pack/contracts/transparency-pack-cli.md``; định dạng tệp: ``data-model.md``.

Cách dùng (từ gốc repo):
  uv run --project backend python tools/transparency_pack.py deps [--node-licenses web-licenses.json]
  uv run --project backend python tools/transparency_pack.py versions [--ledger backend/.state/ledger.sqlite3]
  uv run --project backend python tools/transparency_pack.py check [--only deps|dpia|datasheet]
  uv run --project backend python tools/transparency_pack.py build

Mã thoát: 0 đạt; 1 gói cấm ở nhóm sản phẩm hay tùy chọn; 2 gói cần duyệt hay chưa xác định thiếu lý do đã duyệt;
3 không đọc được tệp đầu vào; 4 nhật ký đứt chuỗi; 5 bảng phụ thuộc lệch tệp khóa; 6 thẻ mô hình (F28 T024);
7 DPIA; 8 datasheet. Lệnh ``check`` và ``build`` in mọi lỗi rồi thoát bằng mã nhỏ nhất khác 0.

Quy tắc: không gọi mạng, không gọi tiến trình con; giấy phép Python đọc từ siêu dữ liệu gói đã cài (hoặc tệp
``--python-licenses`` cho kiểm thử), giấy phép Node đọc từ đầu ra ``pnpm licenses list --json`` đã lưu; không đoán mã
SPDX từ văn bản giấy phép (nhãn mơ hồ và văn bản tự do thành "chưa xác định" tới khi Vai A ánh xạ). Đầu ra tất định:
sắp xếp mọi danh sách, JSON ``sort_keys``, không dấu thời gian chạy.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import inspect
import json
import re
import sqlite3
import sys
import tomllib
from collections.abc import Iterable, Sequence
from contextlib import closing
from dataclasses import dataclass, field
from importlib import metadata
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "docs" / "minh-bach"
REGEN = "uv run --project backend python tools/transparency_pack.py deps"

OK, FORBIDDEN, NO_REASON, UNREADABLE, BROKEN_LEDGER, DRIFT, MODEL_CARD, DPIA, DATASHEET = range(9)

UNKNOWN = "chưa xác định"
SRC_METADATA, SRC_MAPPING, SRC_NONE = "siêu dữ liệu", "ánh xạ", "không có"
GROUP_PRODUCT, GROUP_OPTIONAL, GROUP_DEV = "san-pham", "tuy-chon", "phat-trien"
VERDICT = {"ok": "cho-phep", "review": "can-duyet", "forbidden": "cam", "unknown": "chua-xac-dinh"}
NEEDS_REASON = {"can-duyet", "chua-xac-dinh"}
# Nhãn phân loại không đủ để biết mã SPDX (2 hay 3 điều khoản...): chỉ ánh xạ theo từng gói (research.md R2)
AMBIGUOUS_LABELS = {
    "BSD License",
    "OSI Approved",
    "Other/Proprietary License",
    "Public Domain",
    "Freely Distributable",
}
_SPDX_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+-]*$")


def _load_classifier() -> Any:
    spec = importlib.util.spec_from_file_location(
        "check_licenses", Path(__file__).with_name("check_licenses.py")
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.classify


classify = _load_classifier()


class InputError(Exception):
    """Không đọc được một tệp đầu vào (mã thoát 3)."""


def worst(codes: Iterable[int]) -> int:
    """Mã nhỏ nhất khác 0, hoặc 0 khi mọi bước đạt (contracts/transparency-pack-cli.md)."""
    failing = [c for c in codes if c]
    return min(failing) if failing else OK


def _say(line: str) -> None:
    print(line, flush=True)


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.name  # tệp ngoài repo (thư mục tạm của kiểm thử): không ghi đường dẫn tuyệt đối vào gói


def _sha256(path: Path) -> str:
    """Băm nội dung tệp khóa, đổi CRLF về LF: bản checkout trên Windows (core.autocrlf) và CI cho cùng băm."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _looks_spdx(expr: str) -> bool:
    """Biểu thức có dáng SPDX (định danh nối bằng AND, OR, WITH, có ngoặc); không kiểm danh mục SPDX."""
    tokens = [t for t in re.split(r"[()\s]+", expr.strip()) if t]
    if not tokens:
        return False
    return all(t in {"AND", "OR", "WITH"} or _SPDX_ID.match(t) for t in tokens) and tokens[0].upper() != "SEE"


# ---------------------------------------------------------------------------------------------- ánh xạ, ngoại lệ
@dataclass
class Mapping:
    by_label: dict[str, str] = field(default_factory=dict)
    by_package: dict[tuple[str, str], str] = field(default_factory=dict)
    exceptions: list[dict[str, Any]] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)

    def exception_for(self, name: str, version: str, spdx: str) -> dict[str, Any] | None:
        for row in self.exceptions:
            if _norm(row["goi"]) != _norm(name) and row["goi"] != name:
                continue
            if row.get("phien_ban") not in (None, version):
                continue
            if row.get("spdx") in (spdx, None):
                return row
        return None


def _signed(row: dict[str, Any]) -> bool:
    return bool(str(row.get("vai_duyet") or "").strip() and str(row.get("ngay_duyet") or "").strip())


def load_mapping(path: Path) -> Mapping:
    if not path.exists():
        return Mapping()  # chưa có bảng ánh xạ: mọi nhãn không chuẩn thành chưa xác định
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InputError(f"KHÔNG ĐỌC ĐƯỢC: {_rel(path)} ({exc})") from exc
    mapping = Mapping()
    for row in data.get("anh_xa", []):
        what = row.get("chuoi") or f"{row.get('goi')} {row.get('phien_ban')}"
        if not _signed(row):
            mapping.skipped.append(f"ánh xạ {what}")
            continue
        if row.get("chuoi"):
            if row["chuoi"] in AMBIGUOUS_LABELS:
                mapping.skipped.append(f"ánh xạ {what} (nhãn mơ hồ, phải ánh xạ theo từng gói)")
                continue
            mapping.by_label[row["chuoi"]] = row["spdx"]
        elif row.get("goi") and row.get("phien_ban"):
            mapping.by_package[(_norm(row["goi"]), str(row["phien_ban"]))] = row["spdx"]
    for row in data.get("ngoai_le", []):
        if not _signed(row) or not str(row.get("ly_do") or "").strip():
            mapping.skipped.append(f"ngoại lệ {row.get('goi')}")
            continue
        mapping.exceptions.append(row)
    return mapping


# ---------------------------------------------------------------------------------------------- giấy phép
@dataclass(frozen=True)
class RawLicense:
    expression: str | None = None
    classifiers: tuple[str, ...] = ()
    text: str | None = None


def _python_license_installed(name: str, version: str) -> RawLicense | None:
    try:
        dist = metadata.distribution(name)
    except metadata.PackageNotFoundError:
        return None
    if _norm(dist.metadata["Name"] or name) != _norm(name) or dist.version != version:
        return None  # bản cài khác tệp khóa: không dùng (tệp khóa là nguồn sự thật)
    md = dist.metadata
    labels = tuple(
        c.split("::")[-1].strip() for c in md.get_all("Classifier") or [] if c.startswith("License ::")
    )
    return RawLicense(md.get("License-Expression"), labels, md.get("License"))


def _python_license_file(table: dict[str, Any], name: str, version: str) -> RawLicense | None:
    row = table.get(f"{name}=={version}")
    if row is None:
        return None
    return RawLicense(row.get("License-Expression"), tuple(row.get("Classifier", [])), row.get("License"))


def resolve_spdx(name: str, version: str, raw: RawLicense | None, mapping: Mapping) -> tuple[str, str]:
    """(mã SPDX, nguồn) theo thứ tự của research.md R2; không đoán từ văn bản tự do."""
    if raw is not None and raw.expression and _looks_spdx(raw.expression):
        return raw.expression.strip(), SRC_METADATA
    by_package = mapping.by_package.get((_norm(name), version))
    if by_package:
        return by_package, SRC_MAPPING
    if raw is not None and raw.classifiers:
        mapped = [mapping.by_label.get(label) for label in raw.classifiers]
        if all(mapped):
            return " OR ".join(sorted(set(m for m in mapped if m))), SRC_MAPPING
    return UNKNOWN, SRC_NONE


# ---------------------------------------------------------------------------------------------- tệp khóa Python
@dataclass
class Package:
    ecosystem: str
    name: str
    version: str
    group: str = GROUP_DEV
    direct: bool = False
    platform: str | None = None


def _combine(parent: str | None, edge: str | None) -> str | None:
    if parent is None or edge is None or parent == edge:
        return edge if parent is None else parent
    return f"({parent}) and ({edge})"


class _Closure:
    """Bao đóng bắc cầu có ghi điều kiện nền tảng: ``None`` nghĩa là tới được không điều kiện."""

    def __init__(self) -> None:
        self.markers: dict[str, set[str | None]] = {}

    def platform(self, key: str) -> str | None:
        found = self.markers.get(key, set())
        if None in found or not found:
            return None
        return " or ".join(sorted(m for m in found if m))


def _walk(edges: dict[str, list[tuple[str, str | None]]], roots: list[tuple[str, str | None]]) -> _Closure:
    closure = _Closure()
    stack = list(roots)
    seen: set[tuple[str, str | None]] = set()
    while stack:
        key, marker = stack.pop()
        if (key, marker) in seen or key not in edges:
            continue
        seen.add((key, marker))
        closure.markers.setdefault(key, set()).add(marker)
        if None in closure.markers[key] and marker is not None:
            continue  # đã tới không điều kiện: đường có điều kiện không thêm gì
        stack.extend((child, _combine(marker, m)) for child, m in edges[key])
    return closure


def _uv_edges(pkg: dict[str, Any], packages: dict[str, dict[str, Any]]) -> list[tuple[str, str | None]]:
    out: list[tuple[str, str | None]] = []
    for dep in pkg.get("dependencies", []):
        key = _norm(dep["name"])
        out.append((key, dep.get("marker")))
        target = packages.get(key, {})
        for extra in dep.get("extra", []):  # uvicorn[standard]: kéo theo nhóm tùy chọn của gói đích
            out.extend(
                (_norm(d["name"]), _combine(dep.get("marker"), d.get("marker")))
                for d in target.get("optional-dependencies", {}).get(extra, [])
            )
    return out


def python_packages(lock: Path) -> list[Package]:
    try:
        data = tomllib.loads(lock.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise InputError(f"KHÔNG ĐỌC ĐƯỢC: {_rel(lock)} ({exc})") from exc
    entries = data.get("package", [])
    project = next((p for p in entries if p.get("source", {}).get("editable") == "."), None)
    if project is None:
        raise InputError(f"KHÔNG ĐỌC ĐƯỢC: {_rel(lock)} (không thấy dự án nguồn editable '.')")
    packages = {_norm(p["name"]): p for p in entries if p is not project}
    edges = {key: _uv_edges(p, packages) for key, p in packages.items()}

    def roots(deps: list[dict[str, Any]]) -> list[tuple[str, str | None]]:
        return _uv_edges({"dependencies": deps}, packages)

    product = _walk(edges, roots(project.get("dependencies", [])))
    optional_deps = [d for extra in project.get("optional-dependencies", {}).values() for d in extra]
    optional = _walk(edges, roots(optional_deps))
    dev_deps = [d for group in project.get("dev-dependencies", {}).values() for d in group]
    dev = _walk(edges, roots(dev_deps))
    direct = {_norm(d["name"]) for d in [*project.get("dependencies", []), *optional_deps, *dev_deps]}

    rows = []
    for key, pkg in packages.items():
        row = Package("python", key, str(pkg["version"]), direct=key in direct)
        if key in product.markers:
            row.group, row.platform = GROUP_PRODUCT, product.platform(key)
        elif key in optional.markers:
            row.group, row.platform = GROUP_OPTIONAL, optional.platform(key)
        elif key in dev.markers:
            row.platform = dev.platform(key)
        rows.append(row)
    return rows


# ---------------------------------------------------------------------------------------------- tệp khóa pnpm
def _unquote(text: str) -> str:
    text = text.strip()
    return text[1:-1] if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"" else text


def _split_key(key: str) -> tuple[str, str]:
    """``@scope/ten@1.2.3`` → (``@scope/ten``, ``1.2.3``); bỏ hậu tố peer ``(...)``."""
    key = key.split("(", 1)[0]
    at = key.rfind("@")
    return key[:at], key[at + 1 :]


def _sections(lines: list[str], indent: int) -> dict[str, list[str]]:
    """Gom các khối con ở mức thụt ``indent`` (YAML dạng khối đơn giản của pnpm-lock)."""
    out: dict[str, list[str]] = {}
    current: str | None = None
    pad = " " * indent
    for line in lines:
        if not line.strip():
            continue
        if line.startswith(pad) and not line.startswith(pad + " ") and line.rstrip().endswith(":"):
            current = _unquote(line.strip()[:-1])
            out[current] = []
        elif line.startswith(pad) and not line.startswith(pad + " ") and ":" in line:
            key, _, _ = line.strip().partition(": ")
            current = _unquote(key)
            out[current] = []
        elif current is not None and line.startswith(pad + " "):
            out[current].append(line)
    return out


def _children(block: list[str], indent: int) -> dict[str, str]:
    """``ten: phien_ban`` trong một khối ``dependencies:``."""
    out: dict[str, str] = {}
    for line in block:
        if line.startswith(" " * indent) and not line.startswith(" " * (indent + 1)):
            key, _, value = line.strip().partition(": ")
            out[_unquote(key)] = _unquote(value)
    return out


def node_packages(lock: Path) -> list[Package]:
    try:
        text = lock.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError(f"KHÔNG ĐỌC ĐƯỢC: {_rel(lock)} ({exc})") from exc
    docs = [d for d in re.split(r"(?m)^---\s*$", text) if d.strip()]
    if not docs:
        raise InputError(f"KHÔNG ĐỌC ĐƯỢC: {_rel(lock)} (tệp trống)")
    top = _sections(docs[-1].splitlines(), 0)  # tài liệu thứ hai là cây phụ thuộc của dự án (research.md R1)
    blocks = _sections(top.get("packages", []), 2)
    keys = list(blocks)
    snapshots = _sections(top.get("snapshots", []), 2)
    importer = _sections(_sections(top.get("importers", []), 2).get(".", []), 4)

    edges: dict[str, list[tuple[str, str | None]]] = {}
    for key in keys:
        edges.setdefault(key, [])
    for snap, block in snapshots.items():
        name, version = _split_key(snap)
        sub = _sections(block, 4)
        deps = {
            **_children(sub.get("dependencies", []), 6),
            **_children(sub.get("optionalDependencies", []), 6),
        }
        edges.setdefault(f"{name}@{version}", []).extend(
            (f"{child}@{_split_key(f'{child}@{ver}')[1]}", None) for child, ver in deps.items()
        )

    def roots(section: str) -> list[tuple[str, str | None]]:
        found = []
        for name, version in _children_versions(importer.get(section, [])).items():
            found.append((f"{name}@{version.split('(', 1)[0]}", None))
        return found

    product = _walk(edges, roots("dependencies") + roots("optionalDependencies"))
    direct = {k.rsplit("@", 1)[0] for k, _ in roots("dependencies") + roots("devDependencies")}
    rows = []
    for key in keys:
        name, version = _split_key(key)
        group = GROUP_PRODUCT if key in product.markers else GROUP_DEV
        rows.append(
            Package(
                "node",
                name,
                version,
                group=group,
                direct=name in direct,
                platform=_node_platform(blocks[key]),
            )
        )
    return rows


def _node_platform(block: list[str]) -> str | None:
    """Điều kiện nền tảng của một gói Node (``os``, ``cpu``, ``libc`` trong tệp khóa), ví dụ ``os: darwin; cpu: arm64``."""
    found = []
    for line in block:
        key, _, value = line.strip().partition(": ")
        if key in {"os", "cpu", "libc"}:
            found.append(f"{key}: {value.strip('[]')}")
    return "; ".join(found) or None


def _children_versions(block: list[str]) -> dict[str, str]:
    """``importers['.'].dependencies``: mỗi gói có khối ``specifier`` và ``version``."""
    out: dict[str, str] = {}
    for name, sub in _sections(block, 6).items():
        version = _children(sub, 8).get("version")
        if version:
            out[name] = version
    return out


def _node_license_table(path: Path | None) -> dict[tuple[str, str], str]:
    if path is None:
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InputError(f"KHÔNG ĐỌC ĐƯỢC: {_rel(path)} ({exc})") from exc
    table: dict[tuple[str, str], str] = {}
    for license_name, items in data.items():
        for item in items:
            for version in item.get("versions", []):
                table[(item["name"], version)] = str(item.get("license") or license_name)
    return table


# ---------------------------------------------------------------------------------------------- lệnh deps
@dataclass
class DepsInputs:
    uv_lock: Path
    pnpm_lock: Path
    node_licenses: Path | None
    python_licenses: Path | None
    mapping: Path


def build_rows(inputs: DepsInputs) -> tuple[list[dict[str, Any]], Mapping]:
    mapping = load_mapping(inputs.mapping)
    py_table: dict[str, Any] = {}
    if inputs.python_licenses is not None:
        try:
            py_table = json.loads(inputs.python_licenses.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise InputError(f"KHÔNG ĐỌC ĐƯỢC: {_rel(inputs.python_licenses)} ({exc})") from exc
    node_table = _node_license_table(inputs.node_licenses)

    rows = []
    for pkg in [*python_packages(inputs.uv_lock), *node_packages(inputs.pnpm_lock)]:
        if pkg.platform is not None:
            # Gói chỉ có trên một số nền tảng: máy Windows và máy CI Linux cài khác nhau, nên chỉ lấy giấy phép từ bảng
            # ánh xạ để bảng giống nhau trên mọi máy (research.md R3)
            raw = None
        elif pkg.ecosystem == "python":
            raw = (
                _python_license_file(py_table, pkg.name, pkg.version)
                if inputs.python_licenses is not None
                else _python_license_installed(pkg.name, pkg.version)
            )
        else:
            declared = node_table.get((pkg.name, pkg.version))
            raw = RawLicense(expression=declared) if declared else None
        spdx, source = resolve_spdx(pkg.name, pkg.version, raw, mapping)
        verdict = "chua-xac-dinh" if spdx == UNKNOWN else VERDICT[classify(spdx)]
        reason = approver = None
        if verdict in NEEDS_REASON and (exc := mapping.exception_for(pkg.name, pkg.version, spdx)):
            reason, approver = exc["ly_do"], exc["vai_duyet"]
        rows.append(
            {
                "he_sinh_thai": pkg.ecosystem,
                "ten": pkg.name,
                "phien_ban": pkg.version,
                "nhom": pkg.group,
                "truc_tiep": pkg.direct,
                "spdx": spdx,
                "nguon_spdx": source,
                "phan_loai": verdict,
                "nen_tang": pkg.platform,
                "ly_do": reason,
                "vai_duyet": approver,
            }
        )
    rows.sort(key=lambda r: (r["he_sinh_thai"], r["ten"], r["phien_ban"]))
    return rows, mapping


def table_problems(rows: list[dict[str, Any]], mapping: Mapping) -> list[tuple[int, str]]:
    problems: list[tuple[int, str]] = []
    for r in rows:
        if r["nhom"] == GROUP_DEV:
            continue
        if r["phan_loai"] == "cam":
            problems.append((FORBIDDEN, f"CẤM: {r['ten']} {r['phien_ban']} ({r['spdx']}) nhóm {r['nhom']}"))
        elif r["phan_loai"] in NEEDS_REASON and not r["ly_do"]:
            problems.append((NO_REASON, f"THIẾU LÝ DO: {r['ten']} {r['phien_ban']} ({r['spdx']})"))
    problems.extend(
        (NO_REASON, f"THIẾU DUYỆT: {what} bị bỏ qua vì thiếu vai_duyet, ngay_duyet hoặc ly_do")
        for what in mapping.skipped
    )
    return problems


def _table(rows: list[dict[str, Any]], inputs: DepsInputs) -> dict[str, Any]:
    def count(**match: str) -> int:
        return sum(all(r[k] == v for k, v in match.items()) for r in rows)

    return {
        "nguon": {"uv_lock_sha256": _sha256(inputs.uv_lock), "pnpm_lock_sha256": _sha256(inputs.pnpm_lock)},
        "dong": rows,
        "tong": {
            "python": count(he_sinh_thai="python"),
            "node": count(he_sinh_thai="node"),
            "cam": count(phan_loai="cam"),
            "can_duyet": count(phan_loai="can-duyet"),
            "chua_xac_dinh": count(phan_loai="chua-xac-dinh"),
        },
    }


def _dump(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "có" if value else "không"
    return str(value).replace("|", "\\|")


def _markdown_deps(table: dict[str, Any], inputs: DepsInputs) -> str:
    t = table["tong"]
    lines = [
        "# Bảng phụ thuộc và giấy phép",
        "",
        f"> Sinh bằng `{REGEN}`; không sửa tay. Kiểm lệch bằng lệnh `check` (F28).",
        "",
        f"- Tệp khóa Python: `{_rel(inputs.uv_lock)}`, SHA-256 `{table['nguon']['uv_lock_sha256']}`",
        f"- Tệp khóa Node: `{_rel(inputs.pnpm_lock)}`, SHA-256 `{table['nguon']['pnpm_lock_sha256']}`",
        f"- Tổng: {t['python']} gói Python, {t['node']} gói Node; cấm {t['cam']}, cần duyệt {t['can_duyet']}, "
        f"chưa xác định {t['chua_xac_dinh']}.",
        "- Nhóm `san-pham` và `tuy-chon` bị chặn khi có giấy phép cấm (ADR-0007); `phat-trien` chỉ liệt kê.",
        '- "chưa xác định": gói không khai mã SPDX, chỉ có nhãn mơ hồ hoặc văn bản tự do; công cụ không đoán, Vai A '
        "ánh xạ trong `docs/minh-bach/giay-phep-anh-xa.json` sau khi đọc tệp giấy phép của gói.",
    ]
    for eco, title in (("python", "Python (backend/uv.lock)"), ("node", "Node (web/pnpm-lock.yaml)")):
        lines += [
            "",
            f"## {title}",
            "",
            "| Gói | Phiên bản | Nhóm | Trực tiếp | SPDX | Nguồn SPDX | Phân loại | Nền tảng | Lý do | Vai duyệt |",
            "|---|---|---|---|---|---|---|---|---|---|",
        ]
        lines += [
            "| "
            + " | ".join(
                _cell(r[k])
                for k in (
                    "ten",
                    "phien_ban",
                    "nhom",
                    "truc_tiep",
                    "spdx",
                    "nguon_spdx",
                    "phan_loai",
                    "nen_tang",
                    "ly_do",
                    "vai_duyet",
                )
            )
            + " |"
            for r in table["dong"]
            if r["he_sinh_thai"] == eco
        ]
    return "\n".join(lines) + "\n"


def cmd_deps(inputs: DepsInputs, out: Path) -> int:
    try:
        rows, mapping = build_rows(inputs)
    except InputError as exc:
        _say(str(exc))
        return UNREADABLE
    table = _table(rows, inputs)
    out.mkdir(parents=True, exist_ok=True)
    (out / "phu-thuoc.json").write_text(_dump(table), encoding="utf-8", newline="\n")
    (out / "phu-thuoc.md").write_text(_markdown_deps(table, inputs), encoding="utf-8", newline="\n")
    problems = table_problems(rows, mapping)
    for _, message in problems:
        _say(message)
    return worst(code for code, _ in problems)


def drift_problems(committed: Path, rows: list[dict[str, Any]], inputs: DepsInputs) -> list[str]:
    if not committed.exists():
        return [f"LỆCH: chưa có {_rel(committed)}; chạy: {REGEN}"]
    try:
        old = json.loads(committed.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return [f"LỆCH: {_rel(committed)} không đọc được; chạy: {REGEN}"]
    if old == _table(rows, inputs):
        return []
    before = {(r["he_sinh_thai"], r["ten"]): r["phien_ban"] for r in old.get("dong", [])}
    after = {(r["he_sinh_thai"], r["ten"]): r["phien_ban"] for r in rows}
    found = [
        f"LỆCH: {name} {before.get((eco, name), '(chưa có)')} → {after.get((eco, name), '(đã gỡ)')}; chạy: {REGEN}"
        for eco, name in sorted(before.keys() | after.keys())
        if before.get((eco, name)) != after.get((eco, name))
    ]
    return found or [
        f"LỆCH: bảng đã cam kết khác bản sinh lại (giấy phép, nhóm hoặc băm tệp khóa); chạy: {REGEN}"
    ]


# ---------------------------------------------------------------------------------------------- lệnh versions
VERSION_KINDS = {"ruleset_version": "bo-quy-tac", "model_version": "mo-hinh", "policy_version": "bo-luat"}
ALLOWED_KEYS = ("seq", "at", "action", "actor_kind", "ruleset_version", "model_version", "prev_hash", "hash")


def code_versions() -> list[tuple[str, str, str]]:
    """(loại, giá trị, nơi khai) của các phiên bản khai trong mã (research.md R4)."""
    from cuunan import RULESET_VERSION
    from cuunan.extraction.llm import PROMPT_VERSION
    from cuunan.extraction.service import RULES_VERSION
    from cuunan.policy.engine import POLICY_VERSION
    from cuunan.triage.scoring import TRIAGE_MODEL_VERSION

    return [
        ("bo-quy-tac", RULESET_VERSION, "RULESET_VERSION"),
        ("bo-luat", POLICY_VERSION, "POLICY_VERSION"),
        ("mo-hinh", RULES_VERSION, "RULES_VERSION"),
        ("mo-hinh", PROMPT_VERSION, "PROMPT_VERSION"),
        ("mo-hinh", TRIAGE_MODEL_VERSION, "TRIAGE_MODEL_VERSION"),
    ]


def _ledger_lines(path: Path) -> list[str]:
    """Bản ghi của nhật ký, mỗi bản ghi một chuỗi JSON theo số thứ tự.

    Nhận tệp JSONL hoặc kho SQLite của F02 T016 (``.sqlite3``, ``.sqlite``, ``.db``). Kho không bao giờ mở để ghi,
    nên lệnh không tạo kho rỗng và không đổi tệp; trigger chặn sửa của kho không thay cho phép kiểm băm phía sau.
    """
    from cuunan.ledger.store import is_store_path

    try:
        if is_store_path(path):
            if not path.is_file():
                raise FileNotFoundError(f"không có tệp {path}")
            # Không có tệp -wal thì không ai đang ghi: mở bất biến, SQLite không tạo tệp phụ -wal, -shm. Có tệp -wal
            # (máy chủ đang chạy hay vừa dừng đột ngột) thì mở chỉ đọc để đọc cả phần chưa gộp vào tệp chính.
            mode = "mode=ro" if path.with_name(path.name + "-wal").exists() else "immutable=1"
            with closing(sqlite3.connect(f"{path.resolve().as_uri()}?{mode}", uri=True)) as db:
                return [row[0] for row in db.execute("SELECT entry_json FROM decision_log ORDER BY seq")]
        return [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    except (OSError, UnicodeDecodeError, sqlite3.Error) as exc:
        raise InputError(f"KHÔNG ĐỌC ĐƯỢC: {_rel(path)} ({exc})") from exc


def read_ledger_versions(path: Path) -> tuple[dict[tuple[str, str], list[str]], int, str]:
    """Kiểm chuỗi rồi gom (loại, giá trị) → các mốc ``at``; chỉ đọc khóa được phép và ``payload.policy_version``."""
    from cuunan.ledger.ledger import verify_lines

    lines = _ledger_lines(path)
    hashes = verify_lines(lines)  # ném LedgerIntegrityError với seq đứt đầu tiên
    seen: dict[tuple[str, str], list[str]] = {}
    for line in lines:
        raw = json.loads(line)
        entry = {k: raw.get(k) for k in ALLOWED_KEYS}
        payload = raw.get("payload")
        policy = payload.get("policy_version") if isinstance(payload, dict) else None
        for key, kind in VERSION_KINDS.items():
            value = policy if key == "policy_version" else entry[key]
            if isinstance(value, str) and value:
                seen.setdefault((kind, value), []).append(str(entry["at"]))
    return seen, len(lines), hashes[-1] if hashes else ""


def cmd_versions(ledger: Path | None, out: Path) -> int:
    from cuunan.ledger.ledger import LedgerIntegrityError

    seen: dict[tuple[str, str], list[str]] = {}
    header: list[str]
    if ledger is None:
        header = ["- Chưa có nhật ký lưu bền: bảng chỉ có các phiên bản khai trong mã."]
    else:
        try:
            seen, count, last = read_ledger_versions(ledger)
        except InputError as exc:
            _say(str(exc))
            return UNREADABLE
        except LedgerIntegrityError as exc:
            _say(f"NHẬT KÝ ĐỨT CHUỖI tại seq {exc.seq}")
            return BROKEN_LEDGER
        header = [
            f"- Nhật ký đã đọc: `{_rel(ledger)}`, {count} bản ghi.",
            f"- Băm bản ghi cuối: `{last or '(trống)'}`.",
            "- Chuỗi băm: nguyên vẹn (kiểm bằng `cuunan.ledger.ledger.verify_lines`).",
        ]
    rows = [
        (kind, value, str(len(ats)), min(ats), max(ats), "nhật ký") for (kind, value), ats in seen.items()
    ]
    rows += [
        (kind, value, "0", "", "", f"khai trong mã, chưa thấy trong nhật ký (`{name}`)")
        for kind, value, name in code_versions()
        if (kind, value) not in seen
    ]
    rows.sort()
    text = "\n".join(
        [
            "# Phiên bản bộ quy tắc, mô hình và bộ luật",
            "",
            "> Sinh bằng `uv run --project backend python tools/transparency_pack.py versions --ledger <tệp>`; không "
            "sửa tay. Chỉ đọc các trường phiên bản của nhật ký và khóa `policy_version` của tải trọng; không đọc ghi "
            "chú, lý do hay tọa độ.",
            "",
            *header,
            "- `policy_version` chỉ vào nhật ký khi phán quyết khác CHO_PHEP; phiên bản không thấy trong nhật ký ghi "
            "nhãn riêng để không hiểu nhầm là chưa dùng.",
            "",
            "| Loại | Giá trị | Số bản ghi | Đầu | Cuối | Nguồn |",
            "|---|---|---|---|---|---|",
            *("| " + " | ".join(_cell(c) for c in row) + " |" for row in rows),
        ]
    )
    out.mkdir(parents=True, exist_ok=True)
    (out / "phien-ban.md").write_text(text + "\n", encoding="utf-8", newline="\n")
    return OK


# ---------------------------------------------------------------------------------------------- DPIA
PERSONAL_KINDS = ("cá nhân", "cá nhân nhạy cảm", "không phải cá nhân")
DPIA_COLUMNS = ("Mục đích", "Cơ sở pháp lý", "Nơi lưu", "Thời hạn lưu", "Ai được xem", "Ra khỏi hệ thống")
# Vị trí, sức khỏe, nhóm dễ tổn thương (data-model.md mục 5)
MUST_BE_SENSITIVE = {
    "Location.lat",
    "Location.lon",
    "Location.plus_code",
    "ReportedLocation.lat",
    "ReportedLocation.lon",
    "LocationIn.lat",
    "LocationIn.lon",
    "DeviceLocationIn.lat",  # F05 T037: nút "Gửi vị trí của tôi"
    "DeviceLocationIn.lon",
    "ExtractedRequest.vulnerable",
    "ExtractedRequest.hazards",
    "Incident.vulnerable",
    "Incident.hazards",
}
# Số điện thoại thô và mọi ô chữ tự do: có thể mang dữ liệu cá nhân, không được ghi "không phải cá nhân"
MUST_BE_PERSONAL = {
    "MessageIn.phone",
    "CallIn.phone",  # F05 T041: cán bộ trực nhập tay cuộc gọi
    "CallIn.text",
    "FailedIntakeOut.text_redacted",  # F05 T022: chữ tự do của tin, đã che
    "LoginRequest.password",  # F26 GĐ1: mật khẩu, không bao giờ lưu hay ghi ra
    "ReauthRequest.password",
    "PiiVault.so_that",
    "MessageIn.text",
    "RawMessage.text",
    "Location.raw_text",
    "PriorityIn.reason",
    "CallbackIn.note",
    "LocationIn.note",
    "TeamUpdateIn.note",
    "ReasonIn.reason",
    "PendingDecisionIn.note",
    "ReviewDecision.reason",
    "PlanDecision.note",
}
NET_MODULES = ("httpx", "anthropic", "urllib.request", "http.client", "socket", "requests", "openai")


def contract_fields() -> set[str]:
    """``Lớp.trường`` của mọi hợp đồng: lớp Pydantic của domain.models, api.schemas, hai lớp quyết định, kho PII."""
    import cuunan.api.schemas as schemas
    import cuunan.domain.models as models
    from cuunan.service.center import PlanDecision, ReviewDecision
    from pydantic import BaseModel

    classes: list[type[BaseModel]] = [ReviewDecision, PlanDecision]
    for module in (models, schemas):
        classes += [
            obj
            for obj in vars(module).values()
            if inspect.isclass(obj) and issubclass(obj, BaseModel) and obj.__module__ == module.__name__
        ]
    found = {f"{cls.__name__}.{name}" for cls in classes for name in cls.model_fields}
    return found | {"PiiVault.so_that"}


def _table_rows(text: str, heading: str) -> list[list[str]]:
    """Các dòng bảng (đã tách ô) trong mục ``## heading`` của một tệp Markdown."""
    match = re.search(rf"(?m)^##\s+{re.escape(heading)}\s*$", text)
    if match is None:
        return []
    body = text[match.end() :]
    stop = re.search(r"(?m)^##\s", body)
    body = body[: stop.start()] if stop else body
    rows = []
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("|") or re.match(r"^\|[\s:|-]+\|$", line):
            continue
        rows.append([c.strip() for c in re.split(r"(?<!\\)\|", line.strip("|"))])
    return rows[1:]  # bỏ dòng tiêu đề


def dpia_field_problems(text: str, expected: set[str] | None = None) -> list[str]:
    expected = contract_fields() if expected is None else expected
    rows = _table_rows(text, "Trường dữ liệu")
    seen: dict[str, list[str]] = {}
    problems = []
    for cells in rows:
        key = cells[0].strip("`")
        if key in seen:
            problems.append(f"DPIA: {key} có hai dòng")
        seen[key] = cells
    problems += [f"DPIA: thiếu {key}" for key in sorted(expected - seen.keys())]
    problems += [f"DPIA: thừa {key} (không còn trong mã)" for key in sorted(seen.keys() - expected)]
    for key, cells in sorted(seen.items()):
        kind = cells[1] if len(cells) > 1 else ""
        if kind not in PERSONAL_KINDS:
            problems.append(f"DPIA: {key} loại '{kind}' không thuộc {', '.join(PERSONAL_KINDS)}")
            continue
        if key in MUST_BE_SENSITIVE and kind != "cá nhân nhạy cảm":
            problems.append(f"DPIA: {key} phải là cá nhân nhạy cảm (vị trí, sức khỏe, nhóm dễ tổn thương)")
        if key in MUST_BE_PERSONAL and kind == "không phải cá nhân":
            problems.append(f"DPIA: {key} là số điện thoại hoặc chữ tự do, không được ghi không phải cá nhân")
        if kind != "không phải cá nhân":
            empty = [col for col, value in zip(DPIA_COLUMNS, cells[2:8], strict=False) if not value]
            empty += list(DPIA_COLUMNS[len(cells) - 2 :]) if len(cells) < 8 else []
            if empty:
                problems.append(f"DPIA: {key} trống cột {', '.join(empty)}")
    return problems


def outbound_modules(src: Path) -> set[str]:
    """Mô-đun (``cuunan/…/x.py``) có nhập thư viện gọi mạng, kể cả nhập trong thân hàm."""
    found = set()
    for path in sorted(src.rglob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        names: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names += [node.module] + [f"{node.module}.{a.name}" for a in node.names]
        if any(n == lib or n.startswith(lib + ".") for n in names for lib in NET_MODULES):
            found.add(f"{src.name}/{path.relative_to(src).as_posix()}")
    return found


def dpia_outbound_problems(text: str, src: Path) -> list[str]:
    rows = _table_rows(text, "Luồng dữ liệu ra ngoài")
    listed = {m for cells in rows if len(cells) > 1 for m in re.findall(r"`([^`]+\.py)`", cells[1])}
    problems = [f"DPIA: thiếu kênh {m}" for m in sorted(outbound_modules(src) - listed)]
    for cells in rows:
        if len(cells) < 8:
            problems.append(f"DPIA: kênh {cells[0]} thiếu cột (cần 8 cột)")
        elif cells[7] != "0":
            problems.append(
                f"DPIA: kênh {cells[0]} có dữ liệu cá nhân thật ra nước ngoài khác 0 ({cells[7]})"
            )
    if not any("langsmith" in " ".join(c).lower() and "tắt mặc định" in " ".join(c) for c in rows):
        problems.append("DPIA: thiếu dòng thư viện gửi vết chạy (langsmith) ghi tắt mặc định")
    return problems


# ---------------------------------------------------------------------------------------------- datasheet
DATASHEET_SECTIONS: dict[str, str] = {
    "Mục đích": r"mục đích",
    "Nguồn và mẫu hình": r"nguồn|mẫu hình",
    "Cách sinh": r"cách sinh|sinh bởi|sinh dữ liệu|tái tạo",
    "Tổng hợp hay thật": r"tổng hợp|dữ liệu thật",
    "Quy ước dữ liệu cá nhân": r"dữ liệu cá nhân|số điện thoại|họ tên",
    "Trạng thái rà nhãn": r"rà soát nhãn|rà nhãn|chưa rà|đã rà",
    "Vai trò trong đánh giá": r"vai trò|tập phát triển|giữ riêng|hiệu chuẩn",
    "Giấy phép": r"giấy phép",
    "Giới hạn": r"giới hạn",
}


def datasets(root: Path) -> list[tuple[str, Path]]:
    """(tên bộ dữ liệu, datasheet phải có) theo data-model.md mục 9."""
    found: list[tuple[str, Path]] = []
    scenarios = root / "data" / "scenarios"
    if scenarios.is_dir():
        found += [
            (f"data/scenarios/{d.name}", d / "datasheet.md")
            for d in sorted(scenarios.iterdir())
            if d.is_dir()
        ]
    reference = root / "data" / "reference"
    if reference.is_dir():
        found += [
            (f"data/reference/{f.name}", reference / "datasheet.md")
            for f in sorted(reference.iterdir())
            if f.is_file() and f.name not in {"datasheet.md", "README.md"}
        ]
    cases = root / "eval" / "cases"
    if cases.is_dir():
        found += [(f"eval/cases/{f.name}", cases / "datasheet.md") for f in sorted(cases.glob("*.yaml"))]
    return found


def _scope(text: str, filename: str | None) -> str | None:
    """Phần datasheet áp cho một tệp: mục có tiêu đề nhắc tên tệp, cộng phần chung ngoài mọi mục riêng."""
    if filename is None:
        return text
    lines = text.splitlines()
    heads = [
        (i, len(m.group(1)), m.group(2))
        for i, ln in enumerate(lines)
        if (m := re.match(r"^(#+)\s+(.*)$", ln))
    ]
    own: list[str] = []
    for n, (i, level, title) in enumerate(heads):
        if filename in title:
            end = next((j for j, lv, _ in heads[n + 1 :] if lv <= level), len(lines))
            own += lines[i:end]
    if not own:
        return None
    return "\n".join(own)


def datasheet_problems(root: Path) -> list[str]:
    problems = []
    for name, sheet in datasets(root):
        if not sheet.exists():
            problems.append(f"DATASHEET: {name} thiếu datasheet.md")
            continue
        text = sheet.read_text(encoding="utf-8")
        per_file = None if name.startswith("data/scenarios/") else name.rsplit("/", 1)[1]
        scope = _scope(text, per_file)
        if scope is None:
            problems.append(f"DATASHEET: {name} không có mục riêng trong {_rel(sheet)}")
            continue
        problems += [
            f"DATASHEET: {name} thiếu {section}"
            for section, pattern in DATASHEET_SECTIONS.items()
            if not re.search(pattern, scope, re.IGNORECASE)
        ]
    return problems


# ---------------------------------------------------------------------------------------------- thẻ mô hình (F28 T024)
MODEL_CARD_SECTIONS: dict[str, str] = {
    "Thành phần": r"thành phần",
    "Mục đích dùng": r"mục đích",
    "Cách dùng ngoài phạm vi": r"ngoài phạm vi",
    "Mô hình thật đã dùng": r"mô hình thật|mô hình đã dùng",
    "Bảng chỉ số": r"bảng chỉ số|chỉ số",
    "Giới hạn": r"giới hạn",
    "Ca hỏng đã biết": r"ca hỏng đã biết|lỗi đã biết",
    "Phiên bản": r"phiên bản",
}
MODEL_CARD_COMPONENTS: tuple[tuple[str, str], ...] = (
    ("bộ trích xuất quy tắc", r"quy tắc"),
    ("mô hình ngôn ngữ cục bộ", r"cục bộ|ollama"),
    ("mô hình đám mây", r"đám mây"),
    ("công thức xếp mức", r"xếp mức|đa tiêu chí|triage"),
    ("bộ giải điều động", r"điều động|vroom|bộ giải"),
    ("bộ luật chính sách", r"chính sách|policy"),
)
_FROZEN_ROW_RE = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([0-9a-fA-F]{64})\s*\|")
_METRIC_SOURCE_RE = re.compile(r"^`?([^`#]+?\.json)#([^`#\s]+)`?$")
_FEATURE_ID_RE = re.compile(r"\bF\d{2}\b")


def _load_frozen_hashes(root: Path) -> dict[str, str]:
    frozen = root / "eval" / "FROZEN.md"
    if not frozen.exists():
        return {}
    out: dict[str, str] = {}
    for line in frozen.read_text(encoding="utf-8").splitlines():
        m = _FROZEN_ROW_RE.match(line.strip())
        if m:
            out[m.group(1).strip()] = m.group(2).lower()
    return out


def _parse_float(raw: str) -> float | None:
    s = raw.strip().replace("%", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _lookup_metric_value(report: dict[str, Any], name: str) -> Any:
    metrics = report.get("metrics")
    if isinstance(metrics, dict) and name in metrics:
        entry = metrics[name]
        if isinstance(entry, dict) and "value" in entry:
            return entry["value"]
        return entry
    return report.get(name)


def model_card_section_problems(text: str) -> list[str]:
    """Kiểm đủ các mục bắt buộc, đủ 6 thành phần và ≥ 3 ca hỏng đã biết kèm mã tính năng (F28 T022, T025)."""
    problems: list[str] = []
    headings = [m.group(2) for m in re.finditer(r"(?m)^(#+)\s+(.*)$", text)]
    joined_heads = "\n".join(headings)
    for label, pattern in MODEL_CARD_SECTIONS.items():
        if not re.search(pattern, joined_heads, re.IGNORECASE):
            problems.append(f"THẺ MÔ HÌNH: thiếu mục bắt buộc '{label}'")
    low = text.lower()
    for comp_name, pattern in MODEL_CARD_COMPONENTS:
        if not re.search(pattern, low):
            problems.append(f"THẺ MÔ HÌNH: thiếu thành phần '{comp_name}'")
    if "chưa dùng" not in low:
        problems.append("THẺ MÔ HÌNH: thiếu ghi chú 'chưa dùng' cho mô hình chưa kéo/chưa dùng")
    if "chỉ ở online" not in low:
        problems.append("THẺ MÔ HÌNH: mô hình đám mây phải ghi rõ 'chỉ ở ONLINE'")
    # Đếm số ca hỏng đã biết có mã tính năng (F01..F43) trong mục Ca hỏng đã biết
    fail_sec = re.search(r"(?is)^##+\s+.*ca hỏng đã biết.*?(?=^##+\s+|\Z)", text, re.MULTILINE)
    if fail_sec:
        fail_lines = [
            ln
            for ln in fail_sec.group(0).splitlines()
            if (ln.strip().startswith(("-", "*")) or ln.strip().startswith("|"))
            and not ln.strip().startswith("|---")
            and _FEATURE_ID_RE.search(ln)
        ]
        if len(fail_lines) < 3:
            problems.append("THẺ MÔ HÌNH: mục Ca hỏng đã biết phải có ít nhất 3 ca kèm mã tính năng sửa")
    return problems


_FINAL_CONFIG_RE = re.compile(r"(?m)^.*Cấu hình Chung kết.*$")
_CARD_TEST_REF_RE = re.compile(r"`(backend/tests/[\w/]+\.py)::(test_\w+)`")


def _env_values(path: Path) -> dict[str, str]:
    pairs = (
        ln.split("=", 1) for ln in path.read_text(encoding="utf-8").splitlines() if re.match(r"[A-Z_]+=", ln)
    )
    return {k: v.strip() for k, v in pairs}


def model_card_repo_problems(text: str, root: Path = ROOT) -> list[str]:
    """Thẻ mô hình phải khớp cấu hình Chung kết, sổ luật chính sách và các kiểm thử có thật trong kho (T025)."""
    problems: list[str] = []
    env = _env_values(root / "infra" / "offline" / "demo.env")
    config = _FINAL_CONFIG_RE.search(text)
    if config is None:
        problems.append("THẺ MÔ HÌNH: thiếu dòng 'Cấu hình Chung kết'")
    else:
        for key in ("CUUNAN_MODE", "CUUNAN_LLM_PROVIDER"):
            if f"`{key}={env.get(key)}`" not in config.group(0):
                problems.append(f"THẺ MÔ HÌNH: Cấu hình Chung kết không khớp demo.env ({key}={env.get(key)})")
    if f"`CUUNAN_OLLAMA_MODEL={env.get('CUUNAN_OLLAMA_MODEL')}`" not in text:
        problems.append("THẺ MÔ HÌNH: không nêu đúng mô hình CUUNAN_OLLAMA_MODEL của demo.env")
    rules = root / "backend" / "src" / "cuunan" / "policy" / "rules"
    for path in sorted(rules.glob("pol_[0-9][0-9][0-9]_*.py")):
        rule_id = f"POL-{path.name[4:7]}"
        if rule_id not in text:
            problems.append(f"THẺ MÔ HÌNH: thiếu luật chính sách {rule_id}")
    for file, name in _CARD_TEST_REF_RE.findall(text):
        test_file = root / file
        if not test_file.is_file() or not re.search(
            rf"^def {name}\(", test_file.read_text(encoding="utf-8"), re.MULTILINE
        ):
            problems.append(f"THẺ MÔ HÌNH: kiểm thử không có thật {file}::{name}")
    return problems


def model_card_problems(text: str, root: Path = ROOT) -> list[str]:
    """Kiểm bảng chỉ số của thẻ mô hình theo data-model.md mục 4 (mã thoát 6 khi lỗi)."""
    problems: list[str] = []
    lines = text.splitlines()
    frozen_hashes = _load_frozen_hashes(root)

    in_metrics = False
    seen_header = False
    for lineno, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()
        if stripped.startswith("#"):
            in_metrics = bool(re.search(r"bảng chỉ số|chỉ số", stripped, re.IGNORECASE))
            seen_header = False
            continue
        if not in_metrics:
            continue
        if not stripped.startswith("|"):
            if seen_header:
                in_metrics = False
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) < 5:
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            seen_header = True
            continue
        if cells[0].lower() == "thành phần":
            continue
        if not seen_header:
            continue

        _, _, value_str, source_str, label_str = cells[:5]
        clean_src = source_str.strip().strip("`")
        if not clean_src or clean_src in {"—", "-"}:
            if "[Mục tiêu]" not in label_str:
                problems.append(f"THẺ MÔ HÌNH dòng {lineno}: số không có nguồn bắt buộc gắn nhãn [Mục tiêu]")
            continue

        m = _METRIC_SOURCE_RE.match(source_str)
        if not m:
            problems.append(
                f"THẺ MÔ HÌNH dòng {lineno}: nguồn '{clean_src}' không đúng dạng report.json#<chỉ số>"
            )
            continue
        rel_report, metric_name = m.group(1), m.group(2)
        report_path = root / rel_report
        if not report_path.exists():
            problems.append(f"THẺ MÔ HÌNH dòng {lineno}: không tìm thấy tệp nguồn '{rel_report}'")
            continue
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            problems.append(f"THẺ MÔ HÌNH dòng {lineno}: không đọc được '{rel_report}' ({exc})")
            continue

        mode = str(report.get("mode", "")).strip()
        summary = report.get("summary")
        if not isinstance(summary, dict):
            sib = report_path.with_name("summary.json")
            summary = json.loads(sib.read_text(encoding="utf-8")) if sib.exists() else {}
        role = str(summary.get("dataset_role", "")).strip()

        if role == "phat-trien":
            problems.append(f"THẺ MÔ HÌNH dòng {lineno}: cấm dùng số đo trên tập phát triển ('phat-trien')")
            continue
        if mode != "ket-qua":
            problems.append(
                f"THẺ MÔ HÌNH dòng {lineno}: nguồn ở chế độ '{mode or 'không rõ'}', phải là 'ket-qua'"
            )
            continue
        if role not in {"giu-rieng", "hieu-chuan"}:
            problems.append(
                f"THẺ MÔ HÌNH dòng {lineno}: vai trò tập '{role}' không thuộc giu-rieng/hieu-chuan"
            )
            continue

        files = summary.get("files") if isinstance(summary, dict) else None
        if not isinstance(files, dict) or not files:
            problems.append(f"THẺ MÔ HÌNH dòng {lineno}: nguồn thiếu danh sách băm summary.files")
            continue
        hash_bad = False
        for rel_file, digest in files.items():
            expected_digest = frozen_hashes.get(str(rel_file))
            if expected_digest is None or str(digest).lower() != expected_digest:
                problems.append(f"THẺ MÔ HÌNH dòng {lineno}: băm của '{rel_file}' không khớp eval/FROZEN.md")
                hash_bad = True
                break
        if hash_bad:
            continue

        actual_val = _lookup_metric_value(report, metric_name)
        if actual_val is None:
            problems.append(
                f"THẺ MÔ HÌNH dòng {lineno}: không thấy chỉ số '{metric_name}' trong '{rel_report}'"
            )
            continue
        card_num = _parse_float(value_str)
        actual_num = (
            float(actual_val) if isinstance(actual_val, int | float) else _parse_float(str(actual_val))
        )
        if card_num is not None and actual_num is not None:
            # Chấp nhận dạng tỷ lệ (0.96) hoặc phần trăm (96%) khớp giá trị nguồn
            matches = abs(card_num - actual_num) <= 1e-4 or (
                "%" in value_str and abs(card_num / 100.0 - actual_num) <= 1e-4
            )
            if not matches:
                problems.append(f"THẺ MÔ HÌNH dòng {lineno}: giá trị '{value_str}' lệch nguồn ({actual_val})")
        elif value_str.strip() != str(actual_val).strip():
            problems.append(f"THẺ MÔ HÌNH dòng {lineno}: giá trị '{value_str}' lệch nguồn ({actual_val})")
    return problems


# ---------------------------------------------------------------------------------------------- lệnh check, build
# ------------------------------------------------------------- tự phân loại AI và lưu giữ (F28 T040–T043)
SELF_CLASS_SECTIONS: dict[str, str] = {
    "Mức rủi ro": r"mức rủi ro",
    "Lý do": r"lý do",
    "Căn cứ": r"căn cứ",
    "Biện pháp giám sát": r"biện pháp giám sát",
    "Chưa xác minh": r"chưa xác minh",
}
SELF_CLASS_SOURCES = (
    "134/2025/QH15",
    "142/2026/NĐ-CP",
    "33/2026/QĐ-TTg",
    "91/2025/QH15",
    "356/2025/NĐ-CP",
    "53/2022/NĐ-CP",
)
SELF_CLASS_MEASURES = ("lệnh điều động", "P1", "chuỗi băm", "tin tự động")
SOURCE_CERTAINTY = ("gốc", "thứ cấp")
RETENTION_CLASSES = (
    "tin gốc",
    "kho dữ liệu cá nhân",
    "sự vụ",
    "nhật ký quyết định",
    "bộ đệm kết quả mô hình",
    "bản ghi phát lại",
    "dữ liệu đánh giá",
    "tài khoản người dùng",
)
RETENTION_STATUSES = ("đã thực thi", "thực thi một phần", "chưa thực thi")
_RISK_LEVEL_RE = re.compile(r"rủi ro (cao|trung bình|thấp)", re.IGNORECASE)
_ARTICLE_RE = re.compile(r"\bĐiều \d+")
_AC_RE = re.compile(r"\bAC-F\d{2}-\d{2}\b")
_TEST_REF_RE = re.compile(r"([\w./-]+\.py)::(\w+)")
_LEGAL_BASIS_RE = re.compile(r"\b(Luật|Nghị định|Thông tư|Điều)\b")


def _section(text: str, pattern: str) -> str | None:
    """Thân của mục đầu tiên có tiêu đề khớp ``pattern`` (mọi cấp), tới tiêu đề cùng cấp hoặc cao hơn."""
    heads = list(re.finditer(r"(?m)^(#{1,6})\s+(.*?)\s*$", text))
    for i, head in enumerate(heads):
        if re.search(pattern, head.group(2), re.IGNORECASE):
            level = len(head.group(1))
            end = next((h.start() for h in heads[i + 1 :] if len(h.group(1)) <= level), len(text))
            return text[head.end() : end]
    return None


def _dict_rows(text: str) -> list[dict[str, str]]:
    """Mọi dòng của mọi bảng Markdown trong ``text``, mỗi dòng là dict theo tiêu đề của bảng chứa nó."""
    rows: list[dict[str, str]] = []
    header: list[str] | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            header = None
            continue
        if re.match(r"^\|[\s:|-]+\|$", line):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip("|"))]
        if header is None:
            header = cells
        else:
            rows.append(dict(zip(header, cells, strict=False)))
    return rows


def _spec_acs(root: Path) -> set[str]:
    found: set[str] = set()
    for spec in sorted((root / "specs").glob("*/spec.md")):
        found.update(re.findall(r"\*\*(AC-F\d{2}-\d{2})\*\*", spec.read_text(encoding="utf-8")))
    return found


def _test_exists(root: Path, path: str, name: str) -> bool:
    file = root / path
    if not file.is_file():
        return False
    return (
        re.search(rf"(?m)^\s*(async\s+)?def {re.escape(name)}\(", file.read_text(encoding="utf-8"))
        is not None
    )


def self_classification_problems(text: str, root: Path = ROOT) -> list[str]:
    """Hồ sơ tự phân loại đủ mục của AC-F28-15 và FR-013; căn cứ đủ sáu văn bản của T041 (F28 T040)."""
    tag = "TỰ PHÂN LOẠI: "
    problems: list[str] = []
    sections = {label: _section(text, pattern) for label, pattern in SELF_CLASS_SECTIONS.items()}
    problems += [f"{tag}thiếu mục '{label}'" for label, body in sections.items() if body is None]

    level = sections["Mức rủi ro"]
    if level is not None:
        own = re.split(r"(?m)^#", level, maxsplit=1)[0]
        if not _RISK_LEVEL_RE.search(own):
            problems.append(f"{tag}mục 'Mức rủi ro' không nêu mức (rủi ro cao, trung bình hay thấp)")

    basis = sections["Căn cứ"]
    if basis is not None:
        rows = [r for r in _dict_rows(basis) if "Văn bản" in r]
        problems += [
            f"{tag}căn cứ thiếu {source}"
            for source in SELF_CLASS_SOURCES
            if not any(source in r["Văn bản"] for r in rows)
        ]
        for row in rows:
            doc = row["Văn bản"]
            certainty = row.get("Mức chắc chắn", "").strip().lower()
            if certainty not in SOURCE_CERTAINTY:
                problems.append(
                    f"{tag}căn cứ {doc}: mức chắc chắn '{certainty}' không phải 'gốc' hay 'thứ cấp'"
                )
            article = row.get("Điều khoản", "")
            if not _ARTICLE_RE.search(article) and "chưa xác minh" not in article.lower():
                problems.append(f"{tag}căn cứ {doc} không nêu Điều (hoặc ghi 'chưa xác minh')")
            if certainty == "gốc" and "http" not in row.get("Nguồn đã đọc", ""):
                problems.append(f"{tag}căn cứ {doc}: ghi 'gốc' mà không nêu nơi đọc bản gốc")

    measures = sections["Biện pháp giám sát"]
    if measures is not None:
        rows = [r for r in _dict_rows(measures) if "Biện pháp" in r]
        problems += [
            f"{tag}thiếu biện pháp '{keyword}'"
            for keyword in SELF_CLASS_MEASURES
            if not any(keyword.lower() in r["Biện pháp"].lower() for r in rows)
        ]
        known = _spec_acs(root)
        for row in rows:
            name, evidence = row["Biện pháp"], row.get("Bằng chứng", "")
            acs, tests = _AC_RE.findall(evidence), _TEST_REF_RE.findall(evidence)
            if not acs and not tests:
                problems.append(f"{tag}biện pháp '{name}' không dẫn tới kịch bản chấp nhận hay kiểm thử")
            problems += [
                f"{tag}biện pháp '{name}': không có {ac} trong specs/" for ac in acs if ac not in known
            ]
            problems += [
                f"{tag}biện pháp '{name}': không có kiểm thử {path}::{test}"
                for path, test in tests
                if not _test_exists(root, path, test)
            ]

    todo = sections["Chưa xác minh"]
    if todo is not None and not re.search(r"(?m)^\s*[-*]\s+\S", todo):
        problems.append(f"{tag}mục 'Chưa xác minh' trống")
    return problems


def retention_rows(text: str) -> dict[str, dict[str, str]]:
    """Dòng đầu tiên của mỗi loại dữ liệu trong bảng có cột "Loại dữ liệu"."""
    found: dict[str, dict[str, str]] = {}
    for row in _dict_rows(text):
        name = row.get("Loại dữ liệu")
        if name is None:
            continue
        key = name.strip().strip("`*").lower()
        for data_class in RETENTION_CLASSES:
            if key.startswith(data_class):
                found.setdefault(data_class, row)
    return found


def retention_problems(text: str) -> list[str]:
    """Chính sách lưu giữ đủ tám loại của AC-F28-16 và FR-014 (F28 T040)."""
    tag = "LƯU GIỮ: "
    problems: list[str] = []
    rows = retention_rows(text)
    for data_class in RETENTION_CLASSES:
        row = rows.get(data_class)
        if row is None:
            problems.append(f"{tag}thiếu loại '{data_class}'")
            continue
        period = row.get("Thời hạn", "").strip()
        if "[Mục tiêu]" not in period and not _LEGAL_BASIS_RE.search(period):
            problems.append(f"{tag}'{data_class}': thời hạn '{period}' không có nhãn [Mục tiêu] hay căn cứ")
        if not row.get("Cách xóa hoặc ẩn danh", "").strip():
            problems.append(f"{tag}'{data_class}': thiếu cách xóa hoặc ẩn danh")
        if not row.get("Chỗ thực thi", "").strip():
            problems.append(f"{tag}'{data_class}': thiếu chỗ thực thi")
        status = row.get("Trạng thái", "").strip()
        low = status.lower()
        if not low.startswith(RETENTION_STATUSES):
            problems.append(
                f"{tag}'{data_class}': trạng thái '{status}' không phải đã thực thi, thực thi một phần hay chưa thực thi"
            )
        elif not low.startswith("đã thực thi") and not _FEATURE_ID_RE.search(status):
            said = status.split("(")[0].strip()
            problems.append(f"{tag}'{data_class}': {said} mà không nêu tính năng chịu trách nhiệm")
    return problems


# ------------------------------------------------------------------------------------------------ ghi công
ATTRIBUTION_LICENCES = ("ODbL", "CC BY-IGO")
ATTRIBUTION_STATUSES = ("đang dùng", "thiếu ghi công", "chưa dùng")
_WEB_PATH_RE = re.compile(r"`(web/[\w./\[\]-]+)`")


def attribution_problems(text: str, root: Path = ROOT) -> list[str]:
    """Mục ghi công của AC-F28-18 (F28 T050, T053).

    Mỗi nguồn đang dùng có giấy phép, câu ghi công, nơi hiển thị là tệp có thật trong ``web/`` và chuỗi ghi công mà
    tệp đó thật sự chứa; nguồn chưa dùng nêu tính năng sẽ đưa vào; nguồn đang dùng mà giao diện chưa ghi công thì ghi
    "thiếu ghi công" kèm tính năng phải sửa. Có nguồn ODbL và CC BY-IGO. Có mục rủi ro chủ quyền
    nêu Hoàng Sa, Trường Sa và trỏ tới chỗ thực hiện biện pháp trong mã.
    """
    tag = "GHI CÔNG: "
    problems: list[str] = []
    rows = [r for r in _dict_rows(text) if "Nguồn" in r and "Giấy phép" in r]
    if not rows:
        return [
            f"{tag}thiếu bảng nguồn (cột Nguồn, Giấy phép, Câu ghi công, Nơi hiển thị, Chuỗi trong mã, Trạng thái)"
        ]
    for licence in ATTRIBUTION_LICENCES:
        if not any(licence in r.get("Giấy phép", "") for r in rows):
            problems.append(f"{tag}không có nguồn nào theo giấy phép {licence}")
    for row in rows:
        source = row.get("Nguồn", "").strip() or "?"
        status = row.get("Trạng thái", "").strip()
        if not status.lower().startswith(ATTRIBUTION_STATUSES):
            problems.append(
                f"{tag}'{source}': trạng thái '{status}' không phải đang dùng, thiếu ghi công hay chưa dùng"
            )
            continue
        if status.lower().startswith(("chưa dùng", "thiếu ghi công")):
            if not _FEATURE_ID_RE.search(status):
                said = status.split(";")[0].strip()
                problems.append(f"{tag}'{source}': {said} mà không nêu tính năng chịu trách nhiệm")
            continue
        if not row.get("Câu ghi công", "").strip():
            problems.append(f"{tag}'{source}': thiếu câu ghi công")
        paths = _WEB_PATH_RE.findall(row.get("Nơi hiển thị", ""))
        missing = [p for p in paths if not (root / p).is_file()]
        if not paths or missing:
            problems.append(
                f"{tag}'{source}': nơi hiển thị phải là tệp có thật trong web/ (thiếu: {missing or 'không có'})"
            )
            continue
        needle = row.get("Chuỗi trong mã", "").strip().strip("`")
        if not needle:
            problems.append(f"{tag}'{source}': thiếu chuỗi trong mã")
        elif not any(needle in (root / p).read_text(encoding="utf-8") for p in paths):
            problems.append(f"{tag}'{source}': không tệp nào ở nơi hiển thị chứa '{needle}'")
    risk = _section(text, r"chủ quyền")
    if risk is None:
        problems.append(f"{tag}thiếu mục rủi ro chủ quyền")
    else:
        for name in ("Hoàng Sa", "Trường Sa"):
            if name not in risk:
                problems.append(f"{tag}mục rủi ro chủ quyền không nêu {name}")
        paths = _WEB_PATH_RE.findall(risk)
        if not paths or any(not (root / p).is_file() for p in paths):
            problems.append(
                f"{tag}mục rủi ro chủ quyền phải trỏ tới tệp có thật trong web/ thực hiện biện pháp"
            )
    return problems


# Nguồn ngoài mà mã giao diện nhắc tới: (từ khóa phải có ở cột Nguồn của trang ghi công, mẫu tìm trong web/src).
ON_SCREEN_SOURCES = (
    ("OpenStreetMap", r"OpenStreetMap"),
    ("OCHA", r"OCHA"),
    ("Wikimedia Commons", r"Wikimedia"),
    ("NASA GIBS", r"NASA GIBS"),
    ("Open-Meteo", r"Open-Meteo"),
    ("EMSR848", r"EMSR848|Copernicus EMS"),
    ("GFM", r"Vệ tinh Copernicus"),
    ("Sentinel-2", r"Sentinel-2"),
    ("GLO-30", r"GLO-30"),
    ("Overture", r"Overture"),
    ("Meta và WRI", r"Meta(?:,| và) WRI"),
    ("WorldCover", r"WorldCover"),
    ("Esri", r"\bEsri\b"),
    ("GDACS", r"GDACS"),
)
GEO3D = Path("web") / "public" / "geo3d"
_NOTICE_RE = re.compile(r"web/public/[\w/-]*NOTICE\.md")


def attribution_coverage_problems(text: str, root: Path = ROOT) -> list[str]:
    """Nguồn mà giao diện đang dùng phải có dòng ở trang ghi công (AC-F28-18).

    ``attribution_problems`` chỉ kiểm những dòng đã có. Hàm này đi ngược lại, từ mã giao diện: nguồn được nhắc tên trong
    ``web/src`` mà trang ghi công không có dòng, hoặc mọi dòng của nó ghi "chưa dùng", là lỗi. Tệp giao diện được dẫn
    làm nơi hiển thị phải có màn nhập vào; tệp không ai nhập thì người xem không thấy câu ghi công trong đó.
    """
    tag = "GHI CÔNG: "
    problems: list[str] = []
    rows = [r for r in _dict_rows(text) if "Nguồn" in r and "Giấy phép" in r]
    src = root / "web" / "src"
    code = {
        path: path.read_text(encoding="utf-8")
        for path in sorted(src.rglob("*.ts*"))
        if path.name != "schema.d.ts"
    }
    for keyword, pattern in ON_SCREEN_SOURCES:
        users = [path for path, body in code.items() if re.search(pattern, body)]
        if not users:
            continue
        mine = [r for r in rows if keyword in r["Nguồn"]]
        if not mine:
            problems.append(
                f"{tag}giao diện dùng {keyword} ({_rel(users[0])}) mà trang ghi công không có dòng"
            )
        elif all(r.get("Trạng thái", "").strip().lower().startswith("chưa dùng") for r in mine):
            problems.append(
                f"{tag}giao diện dùng {keyword} ({_rel(users[0])}) mà trang ghi công ghi chưa dùng"
            )
    imported = "\n".join(code.values())
    for row in rows:
        if not row.get("Trạng thái", "").strip().lower().startswith("đang dùng"):
            continue
        for shown in _WEB_PATH_RE.findall(row.get("Nơi hiển thị", "")):
            if not shown.startswith("web/src/components/") or not (root / shown).is_file():
                continue
            if not re.search(rf"""["'][^"']*/{re.escape(Path(shown).stem)}["']""", imported):
                problems.append(
                    f"{tag}'{row['Nguồn'].strip()}': {shown} không được màn nào nhập, câu ghi công không hiện"
                )
    return problems


def geo3d_notice_problems(root: Path = ROOT) -> list[str]:
    """Mọi tệp của hai màn 3D có nguồn ở ``web/public/geo3d/NOTICE.md``; tệp NOTICE mà công cụ dữ liệu dẫn phải có thật."""
    tag = "GHI CÔNG 3D: "
    problems = [
        f"{tag}{_rel(tool)} dẫn {name} không có trong repo"
        for tool in sorted((root / "data" / "tools").rglob("*.py"))
        for name in sorted(set(_NOTICE_RE.findall(tool.read_text(encoding="utf-8"))))
        if not (root / name).is_file()
    ]
    notice = root / GEO3D / "NOTICE.md"
    if not notice.is_file():
        return [*problems, f"{tag}chưa có {GEO3D.as_posix()}/NOTICE.md"]
    text = notice.read_text(encoding="utf-8")
    for folder in sorted(p for p in (root / GEO3D).iterdir() if p.is_dir()):
        section = _section(text, rf"`{re.escape(folder.name)}/`")
        if section is None:
            problems.append(f"{tag}NOTICE.md thiếu mục cho thư mục {folder.name}/")
            continue
        for item in sorted(folder.iterdir()):
            name = f"{item.name}/" if item.is_dir() else item.name
            if f"`{name}`" not in section and f"`*{item.suffix or '/'}`" not in section:
                problems.append(f"{tag}NOTICE.md không nêu nguồn của {folder.name}/{name}")
    return problems


# --------------------------------------------------------------------------------------------- rủi ro DPIA
DPIA_AC13_SAMPLE = "cuu voi, nuoc ngap toi mai roi, nha ong Nguyen Van T. o thon 3, goi so may ban nha"


def dpia_risk_problems(text: str, root: Path = ROOT) -> list[str]:
    """Rủi ro mở của DPIA trung thực (AC-F28-13, F28 T032).

    Trạng thái chỉ là mở hoặc đóng; mọi kiểm thử được dẫn phải có trong repo, rủi ro đóng phải dẫn ít nhất một; còn rủi
    ro che số máy bàn hay họ tên đang mở thì không được có cụm "đã che hết"; mục rủi ro trích tin mẫu không dấu của
    AC-F28-13.
    """
    tag = "DPIA RỦI RO: "
    section = _section(text, r"^Rủi ro")
    if section is None:
        return [f"{tag}thiếu mục Rủi ro mở"]
    problems: list[str] = []
    rows = [r for r in _dict_rows(section) if "Mã" in r]
    if not rows:
        problems.append(f"{tag}thiếu bảng rủi ro")
    masking_open = False
    for row in rows:
        code = row.get("Mã", "?").strip()
        status_key = next((k for k in row if k.startswith("Trạng thái")), "")
        tests_key = next((k for k in row if k.startswith("Kiểm thử")), "")
        status = row.get(status_key, "").strip().lower()
        refs = _TEST_REF_RE.findall(row.get(tests_key, ""))
        if status not in ("mở", "đóng"):
            problems.append(f"{tag}{code}: trạng thái '{status}' không phải mở hay đóng")
        if status == "đóng" and not refs:
            problems.append(f"{tag}{code}: ghi đóng mà không dẫn kiểm thử đóng rủi ro")
        for path, name in refs:
            if not _test_exists(root, path, name):
                problems.append(f"{tag}{code}: kiểm thử {path}::{name} không có trong repo")
        description = row.get("Mô tả", "").lower()
        if status == "mở" and ("máy bàn" in description or "họ tên" in description):
            masking_open = True
    if masking_open and "đã che hết" in text.lower():
        problems.append(f"{tag}còn rủi ro che số máy bàn hay họ tên đang mở mà tài liệu ghi 'đã che hết'")
    if DPIA_AC13_SAMPLE not in section:
        problems.append(f"{tag}mục rủi ro chưa trích tin mẫu không dấu của AC-F28-13")
    return problems


INCIDENT_BASES = ("Luật 134/2025/QH15 Điều 12", "Luật 91/2025/QH15 Điều 23")
NO_FUNCTION = "không dựa vào chức năng"


def incident_problems(text: str, root: Path = ROOT) -> list[str]:
    """Quy trình xử lý sự cố (F28 T072): mỗi bước làm được ngay, và bước nào dựa vào chức năng thì chức năng có kiểm thử.

    Bảng các bước có cột Bước, Ai làm, Kênh hoặc chức năng, Mốc thời gian, Kiểm thử. Ô kiểm thử dẫn kiểm thử có thật,
    hoặc ghi "không dựa vào chức năng" cho bước chỉ là việc của người (gọi điện, gửi văn bản). Văn bản nêu cả hai căn cứ
    báo sự cố: Luật 134/2025/QH15 Điều 12 (sự cố AI) và Luật 91/2025/QH15 Điều 23 (vi phạm dữ liệu cá nhân).
    """
    tag = "SỰ CỐ: "
    problems = [f"{tag}thiếu căn cứ {basis}" for basis in INCIDENT_BASES if basis not in text]
    rows = [r for r in _dict_rows(text) if "Bước" in r and "Ai làm" in r]
    if not rows:
        return [
            *problems,
            f"{tag}thiếu bảng các bước (cột Bước, Ai làm, Kênh hoặc chức năng, Mốc thời gian, Kiểm thử)",
        ]
    for row in rows:
        step = row["Bước"].strip()
        for column, label in (
            ("Ai làm", "ai làm"),
            ("Kênh hoặc chức năng", "kênh"),
            ("Mốc thời gian", "mốc thời gian"),
        ):
            if not row.get(column, "").strip():
                problems.append(f"{tag}{step}: thiếu {label}")
        cell = row.get("Kiểm thử", "")
        refs = _TEST_REF_RE.findall(cell)
        if not refs and NO_FUNCTION not in cell:
            problems.append(
                f"{tag}{step}: thiếu kiểm thử (ghi '{NO_FUNCTION}' nếu bước không dùng chức năng nào)"
            )
        problems += [
            f"{tag}{step}: kiểm thử {path}::{name} không có trong repo"
            for path, name in refs
            if not _test_exists(root, path, name)
        ]
    return problems


_LAW_RE = re.compile(r"\b(Luật|Nghị định|Quyết định|Thông tư) (\d+/\d{4}/[\w-]+)")
_ARTICLE_NO_RE = re.compile(r"\bĐiều (\d+)")


def _cited_laws(cell: str) -> list[tuple[str, str, list[str]]]:
    """Văn bản nêu trong ô theo thứ tự: (loại, số hiệu, các Điều nêu sau nó và trước văn bản kế tiếp)."""
    hits = list(_LAW_RE.finditer(cell))
    cited = []
    for i, hit in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(cell)
        cited.append((hit.group(1), hit.group(2), _ARTICLE_NO_RE.findall(cell[hit.end() : end])))
    return cited


def _source_certainty(sources: str) -> tuple[set[str], dict[tuple[str, str], str]]:
    """Số hiệu văn bản ở mục Căn cứ của hồ sơ tự phân loại, và mức chắc chắn của từng cặp (số hiệu, Điều)."""
    laws: set[str] = set()
    certainty: dict[tuple[str, str], str] = {}
    for row in _dict_rows(sources):
        if "Văn bản" not in row or "Mức chắc chắn" not in row:
            continue
        found = _LAW_RE.search(row["Văn bản"])
        if found is None:
            continue
        number = found.group(2)
        laws.add(number)
        level = row["Mức chắc chắn"].strip().lower()
        for article in _ARTICLE_NO_RE.findall(row.get("Điều khoản", "")):
            if certainty.get((number, article)) != "gốc":
                certainty[(number, article)] = level
    return laws, certainty


def dpia_legal_basis_problems(text: str, sources: str) -> list[str]:
    """Cơ sở pháp lý của DPIA (F28 T034): mỗi ô có nội dung nêu văn bản kèm Điều.

    Mỗi cặp văn bản và Điều phải có ở mục Căn cứ của ``tu-phan-loai-ai.md``, nơi ghi mức chắc chắn của nguồn. Văn bản
    mới đọc thứ cấp thì ô phải ghi "thứ cấp", để người đọc DPIA không hiểu nhầm là đã đọc bản gốc.
    """
    tag = "DPIA: cơ sở pháp lý "
    laws, certainty = _source_certainty(sources)
    problems: list[str] = []
    for row in _dict_rows(text):
        cell = row.get("Cơ sở pháp lý", "").strip()
        if not cell:
            continue
        field = next(iter(row.values()), "").strip()
        cited = _cited_laws(cell)
        if not cited:
            problems.append(f"{tag}{field}: không nêu văn bản")
        for kind, number, articles in cited:
            name = f"{kind} {number}"
            if not articles:
                problems.append(f"{tag}{field}: {name} chưa nêu Điều")
            elif number not in laws:
                problems.append(f"{tag}{field}: {name} không có ở mục Căn cứ của tu-phan-loai-ai.md")
            for article in articles if number in laws else []:
                level = certainty.get((number, article))
                if level is None:
                    problems.append(f"{tag}{field}: Điều {article} của {name} không có ở mục Căn cứ")
                elif level != "gốc" and "thứ cấp" not in cell.lower():
                    problems.append(
                        f"{tag}{field}: {name} Điều {article} mới đọc thứ cấp mà ô không ghi 'thứ cấp'"
                    )
    return problems


def cmd_check(inputs: DepsInputs, out: Path, only: str, src: Path, root: Path) -> int:
    codes: list[int] = []
    if only in {"all", "deps"}:
        try:
            rows, mapping = build_rows(inputs)
        except InputError as exc:
            _say(str(exc))
            return UNREADABLE
        problems = table_problems(rows, mapping)
        problems += [(DRIFT, m) for m in drift_problems(out / "phu-thuoc.json", rows, inputs)]
        for code, message in problems:
            _say(message)
            codes.append(code)
    if only in {"all", "model-card"}:
        card = out / "the-mo-hinh.md"
        eval_root = out.parent if (out.parent / "eval").exists() else root
        if not card.exists():
            found_mc = [f"THẺ MÔ HÌNH: chưa có {_rel(card)}"]
        else:
            mc_text = card.read_text(encoding="utf-8")
            found_mc = model_card_problems(mc_text, root=eval_root)
            if only == "all":
                found_mc += model_card_section_problems(mc_text) + model_card_repo_problems(mc_text)
        for message in found_mc:
            _say(message)
            codes.append(MODEL_CARD)
    if only in {"all", "dpia"}:
        dpia = out / "dpia.md"
        if not dpia.exists():
            found = [f"DPIA: chưa có {_rel(dpia)}"]
        else:
            text = dpia.read_text(encoding="utf-8")
            sources_path = out / "tu-phan-loai-ai.md"
            sources = sources_path.read_text(encoding="utf-8") if sources_path.exists() else ""
            found = (
                dpia_field_problems(text)
                + dpia_outbound_problems(text, src)
                + dpia_legal_basis_problems(text, sources)
                + dpia_risk_problems(text, root)
            )
        procedure = out / "quy-trinh-su-co.md"
        if procedure.exists():
            found += incident_problems(procedure.read_text(encoding="utf-8"), root)
        else:
            found.append(f"SỰ CỐ: chưa có {_rel(procedure)} (F28 T072)")
        for message in found:
            _say(message)
            codes.append(DPIA)
    if only in {"all", "datasheet"}:
        for message in datasheet_problems(root):
            _say(message)
            codes.append(DATASHEET)
    return worst(codes)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="transparency_pack", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("deps", "versions", "check", "build"):
        p = sub.add_parser(name)
        p.add_argument("--out", type=Path, default=DEFAULT_OUT, help="thư mục gói (mặc định docs/minh-bach)")
        if name in {"deps", "check", "build"}:
            p.add_argument("--uv-lock", type=Path, default=ROOT / "backend" / "uv.lock")
            p.add_argument("--pnpm-lock", type=Path, default=ROOT / "web" / "pnpm-lock.yaml")
            p.add_argument("--node-licenses", type=Path, help="đầu ra `pnpm licenses list --json` đã lưu")
            p.add_argument(
                "--python-licenses", type=Path, help="bảng giấy phép Python thay cho gói đã cài (kiểm thử)"
            )
            p.add_argument("--mapping", type=Path, default=None, help="mặc định <out>/giay-phep-anh-xa.json")
        if name in {"versions", "build"}:
            p.add_argument("--ledger", type=Path, help="nhật ký JSONL (bản lưu trữ hoặc bản xuất)")
        if name == "check":
            p.add_argument(
                "--only", choices=("all", "deps", "model-card", "dpia", "datasheet"), default="all"
            )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    out: Path = args.out
    if args.cmd == "versions":
        return cmd_versions(args.ledger, out)
    inputs = DepsInputs(
        uv_lock=args.uv_lock,
        pnpm_lock=args.pnpm_lock,
        node_licenses=args.node_licenses,
        python_licenses=args.python_licenses,
        mapping=args.mapping or out / "giay-phep-anh-xa.json",
    )
    for path in (inputs.uv_lock, inputs.pnpm_lock):
        if not path.exists():
            _say(f"KHÔNG ĐỌC ĐƯỢC: {_rel(path)} (không có tệp)")
            return UNREADABLE
    src = ROOT / "backend" / "src" / "cuunan"
    if args.cmd == "deps":
        return cmd_deps(inputs, out)
    if args.cmd == "check":
        return cmd_check(inputs, out, args.only, src, ROOT)
    deps = cmd_deps(inputs, out)  # build: deps → versions → check
    if deps == UNREADABLE:
        return deps
    versions = cmd_versions(args.ledger, out)
    if versions in {UNREADABLE, BROKEN_LEDGER}:
        return versions
    return cmd_check(inputs, out, "all", src, ROOT)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.exit(main())
