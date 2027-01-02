"""F01 T042: bảng "Danh sách chuyển hợp lệ" của docs/kien-truc/README.md khớp ``ALLOWED_ACTORS`` của lõi miền.

Mỗi cặp (từ, sang) trong bảng mã có đúng một dòng trong tài liệu và ngược lại; cột tác nhân mở đầu bằng nhãn chuẩn của
tập tác nhân ở mã (phần giải thích thêm đặt trong ngoặc sau nhãn). Sơ đồ trạng thái có đủ các cạnh. Đổi bảng chuyển mà
quên tài liệu thì kiểm thử này đỏ.
"""

from __future__ import annotations

import re
from pathlib import Path

from cuunan.domain.enums import Role
from cuunan.domain.state_machine import ALLOWED_ACTORS, ANY_HUMAN, SYSTEM_ACTOR

DOC = Path(__file__).resolve().parents[2] / "docs" / "kien-truc" / "README.md"
_ROW = re.compile(r"^\| (\d+) \| `(\w+)` \| `(\w+)` \| .* \| (.*?) \| (.*?) \|$")
_EDGE = re.compile(r"^\s+(\w+) --> (\w+)")


def _label(actors: frozenset) -> str:
    if actors == {SYSTEM_ACTOR}:
        return "Hệ thống"
    if actors == {ANY_HUMAN}:
        return "Người"
    if actors == {SYSTEM_ACTOR, ANY_HUMAN}:
        return "Hệ thống hoặc người"
    order = [Role.TRUC_XA, Role.DOI_TRUONG, Role.CHI_HUY]
    roles = [f"`{r.value}`" for r in order if r in actors]
    assert len(roles) == len(actors), f"tập tác nhân chưa có nhãn: {actors}"
    return "Người, vai trò " + " hoặc ".join(roles)


def _section(text: str) -> list[str]:
    start = text.index("### Danh sách chuyển hợp lệ")
    end = text.index("### ", start + 4)
    return text[start:end].splitlines()


def test_transition_table_matches_allowed_actors():
    rows = [m for line in _section(DOC.read_text(encoding="utf-8")) if (m := _ROW.match(line))]
    assert [int(m.group(1)) for m in rows] == list(range(1, len(rows) + 1)), "số thứ tự dòng phải liền nhau"
    pairs = [(m.group(2), m.group(3)) for m in rows]
    expected = {(a.value, b.value) for a, b in ALLOWED_ACTORS}
    assert len(pairs) == len(set(pairs)), "một chuyển chỉ có một dòng"
    assert set(pairs) == expected, {"thiếu": expected - set(pairs), "thừa": set(pairs) - expected}
    for m in rows:
        src, dst, actor_cell = m.group(2), m.group(3), m.group(4)
        allowed = next(v for (a, b), v in ALLOWED_ACTORS.items() if a.value == src and b.value == dst)
        assert actor_cell.split(" (", 1)[0] == _label(allowed), (m.group(1), src, dst, actor_cell)


def test_state_diagram_has_every_transition():
    text = DOC.read_text(encoding="utf-8")
    diagram = text[text.index("stateDiagram-v2") : text.index("```", text.index("stateDiagram-v2"))]
    edges = {(m.group(1), m.group(2)) for line in diagram.splitlines() if (m := _EDGE.match(line))}
    edges = {e for e in edges if "[*]" not in e}
    assert {(a.value, b.value) for a, b in ALLOWED_ACTORS} <= edges


def test_count_sentence_matches():
    words = {26: "Hai mươi sáu", 27: "Hai mươi bảy", 28: "Hai mươi tám", 29: "Hai mươi chín", 30: "Ba mươi"}
    assert f"{words[len(ALLOWED_ACTORS)]} chuyển giữa các trạng thái" in DOC.read_text(encoding="utf-8")
