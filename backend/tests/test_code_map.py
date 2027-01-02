"""Bản đồ mã nguồn (``docs/BAN-DO-MA.md``) phải khớp cây mã: đường dẫn có thật, không sót gói nào của ``cuunan``.

Người mới đọc trang này trước. Trang chỉ sai một đường dẫn là họ mất lòng tin vào cả trang.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CODE_MAP = ROOT / "docs" / "BAN-DO-MA.md"
README = ROOT / "README.md"
PACKAGE = ROOT / "backend" / "src" / "cuunan"
WEB_PAGES = ROOT / "web" / "src" / "app"

# Đường dẫn trong dấu `…`, bắt đầu bằng một thư mục gốc của kho
_PATH = re.compile(r"`((?:backend|web|data|eval|tools|infra|docs|specs)/[^`\s*<]*)`")
_LINK = re.compile(r"\]\((?!https?:)([^)#\s]+)\)|src=\"(?!https?:)([^\"]+)\"")


def test_every_path_in_the_code_map_exists():
    paths = _PATH.findall(CODE_MAP.read_text(encoding="utf-8"))
    assert len(paths) > 60
    assert [p for p in paths if not (ROOT / p).exists()] == []


def test_every_backend_package_is_described():
    text = CODE_MAP.read_text(encoding="utf-8")
    listed = set(re.findall(r"^\| `(\w+)/` \|", text, re.M))
    packages = {p.parent.name for p in PACKAGE.glob("*/*.py")}
    assert listed == packages


def test_every_console_page_is_listed():
    text = CODE_MAP.read_text(encoding="utf-8")
    routes = set()
    for page in WEB_PAGES.rglob("page.tsx"):
        parts = [p for p in page.parent.relative_to(WEB_PAGES).parts if not p.startswith("(")]
        routes.add("/" + "/".join(parts))
    assert routes
    assert sorted(r for r in routes if f"`{r}`" not in text) == []


def test_functions_named_in_the_code_map_exist():
    text = CODE_MAP.read_text(encoding="utf-8")
    passage = text.split("Tìm theo tên hàm:")[1].split("\n\n")[0]
    names = re.findall(r"`(\w+)`", passage)
    source = (PACKAGE / "service" / "center.py").read_text(encoding="utf-8")
    assert len(names) >= 10
    assert [n for n in names if not re.search(rf"^    def {n}\(", source, re.M)] == []


@pytest.mark.parametrize("doc", [README, CODE_MAP], ids=["readme", "ban-do-ma"])
def test_local_links_resolve(doc: Path):
    found = [a or b for a, b in _LINK.findall(doc.read_text(encoding="utf-8"))]
    assert found
    assert [link for link in found if not (doc.parent / link).exists()] == []
