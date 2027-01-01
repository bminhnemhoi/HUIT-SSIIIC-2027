"""Hình 2.3 — Máy trạng thái sự vụ: 16 trạng thái, 28 chuyển hợp lệ.

Cạnh sinh tự động từ bảng ALLOWED trong backend/src/cuunan/domain/state_machine.py (đọc bằng ast, không chép
tay); script dừng nếu bảng không còn đúng 16 trạng thái và 28 chuyển. Mặc định đọc cây mã chứa tệp này; biến môi trường
HUIT_FIX trỏ sang cây mã khác.
Cạnh chỉ con người được làm (nét xanh đậm) cũng đọc từ bảng ALLOWED_ACTORS cùng tệp. Nhãn I1, I2, I4, I5, I6 là bất biến gắn
với cạnh đó; ESCALATED → TRIAGED (rút đề nghị) và ASSIGNED → TRIAGED (thu hồi lệnh) do người chỉ huy làm, kèm lý do.
Bố cục: lưới 4 cột × 5 hàng đặt tay (neato -n2), vùng nhóm vẽ nền, đường nối là đoạn thẳng.
"""

from __future__ import annotations

import ast
import os
import sys
from pathlib import Path

from figlib import Canvas

HUMAN = "#1F4E79"
ROOT = Path(os.environ.get("HUIT_FIX", Path(__file__).resolve().parents[5]))
SM = ROOT / "backend/src/cuunan/domain/state_machine.py"


def read_allowed(path: Path) -> dict[str, list[str]]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "ALLOWED"
        ):
            table = node.value
            break
    else:
        raise SystemExit("không tìm thấy ALLOWED")
    assert isinstance(table, ast.Dict)
    out: dict[str, list[str]] = {}
    for k, v in zip(table.keys, table.values, strict=True):
        assert isinstance(k, ast.Attribute) and isinstance(v, ast.Call)
        targets: list[str] = []
        if v.args:
            s = v.args[0]
            assert isinstance(s, ast.Set)
            targets = sorted(e.attr for e in s.elts if isinstance(e, ast.Attribute))
        out[k.attr] = targets
    return out


ALLOWED = read_allowed(SM)
EDGES = [(a, b) for a, bs in ALLOWED.items() for b in bs]
if len(ALLOWED) != 16 or len(EDGES) != 28:
    raise SystemExit(f"bảng ALLOWED đã đổi: {len(ALLOWED)} trạng thái, {len(EDGES)} chuyển; cập nhật hình")

VI = {
    "RECEIVED": "đã tiếp nhận",
    "NORMALISED": "đã chuẩn hóa",
    "NEED_INFO": "thiếu thông tin",
    "CLUSTERED": "đã gộp cụm",
    "UNCONFIRMED": "chưa xác minh",
    "CONFIRMED": "đã xác minh",
    "TRIAGED": "đã xếp mức",
    "REVIEW": "chờ người duyệt",
    "PROPOSED": "đã đề xuất đội",
    "ASSIGNED": "đã giao đội",
    "EN_ROUTE": "đội đang tới",
    "BLOCKED": "không tiếp cận được",
    "ESCALATED": "đề nghị cấp trên",
    "STALE": "quá hạn, chờ xác nhận",
    "REJECTED": "người đã bác bỏ",
    "RESOLVED": "đã an toàn, đóng",
}
assert set(VI) == set(ALLOWED)

# lưới: biên cột và biên hàng (điểm, gốc trên trái)
XB = [4, 112, 222, 340, 450]
YB = [4, 78, 152, 238, 324, 398]
W, LEG = 454, 40
H = YB[-1] + LEG
CX = [(XB[i] + XB[i + 1]) / 2 for i in range(4)]
CY = [(YB[j] + YB[j + 1]) / 2 + 6 for j in range(5)]
CY[2] += 7  # chừa chỗ cho đường BLOCKED → TRIAGED đi phía trên PROPOSED
CELL = {  # trạng thái → (cột, hàng)
    "RECEIVED": (0, 0),
    "NORMALISED": (1, 0),
    "NEED_INFO": (2, 0),
    "CLUSTERED": (1, 1),
    "UNCONFIRMED": (2, 1),
    "CONFIRMED": (3, 1),
    "BLOCKED": (0, 2),
    "PROPOSED": (1, 2),
    "TRIAGED": (2, 2),
    "REVIEW": (3, 2),
    "EN_ROUTE": (0, 3),
    "ASSIGNED": (1, 3),
    "ESCALATED": (2, 3),
    "REJECTED": (3, 3),
    "RESOLVED": (1, 4),
    "STALE": (3, 4),
}
assert set(CELL) == set(ALLOWED)

c = Canvas(W, H)
G = 3  # khe giữa các vùng


def cells(col0: int, col1: int, row0: int, row1: int) -> tuple[float, float, float, float]:
    return XB[col0] + G, YB[row0] + G, XB[col1 + 1] - G, YB[row1 + 1] - G


def region(points: list[tuple[float, float]], fill: str) -> None:
    coords = " ".join(c._p(x, y) for x, y in points)
    c.bg.append(f"S 5 -solid S 18 -setlinewidth(0.7) c 7 -#B5B5B5 C 7 -{fill} P {len(points)} {coords}")


F1, F2 = "#F2F2F2", "#E8EEF4"
x0, y0, x1, y1 = cells(0, 2, 0, 0)
region([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], F1)  # Tiếp nhận
x0, y0, x1, y1 = cells(1, 3, 1, 1)
region([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], F2)  # Kiểm chứng
x0, y0, x1, y1 = cells(0, 0, 2, 3)
region([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], F2)  # Hiện trường
# Quyết định: hàng 3 cột 1–3 cộng ô ASSIGNED (cột 1, hàng 4)
a0, b0, a1, b1 = cells(1, 3, 2, 2)
_, _, c1r, d1 = cells(1, 1, 3, 3)
region([(a0, b0), (a1, b0), (a1, b1), (c1r, b1), (c1r, d1), (a0, d1)], F1)
# Kết thúc và ngoại lệ: ô (2,4), (3,4) cộng hàng 5 cột 1–3
e0, f0, e1, _ = cells(2, 3, 3, 3)
g0, h0, g1, h1 = cells(1, 3, 4, 4)
region([(e0, f0), (e1, f0), (e1, h1), (g0, h1), (g0, h0), (e0, h0)], F2)

TITLE = {"fontsize": 10, "fontcolor": "#555555"}
c.text_left("g1", XB[0] + 8, YB[0] + 12, "Tiếp nhận", 80, **TITLE)
c.text_left("g2", XB[1] + 8, YB[1] + 12, "Kiểm chứng", 80, **TITLE)
c.text_left("g3", XB[0] + 8, YB[2] + 12, "Hiện trường", 80, **TITLE)
c.text_left("g4", XB[1] + 8, YB[2] + 12, "Quyết định", 80, **TITLE)
c.text_left("g5", XB[2] + 4, YB[5] - 12, "Kết thúc và ngoại lệ", 110, **TITLE)

for s, (col, row) in CELL.items():
    lab = f'<B>{s}</B><BR/><FONT POINT-SIZE="9.5">{VI[s]}</FONT>'
    extra = {"peripheries": 2} if s == "RESOLVED" else {}
    c.node(s, CX[col], CY[row], lab, html=True, fontsize=10.5, **extra)
c.node(
    "start",
    XB[1] - 6,
    YB[0] + 14,
    "",
    shape="circle",
    style="filled",
    fillcolor="#222222",
    width=0.12,
    height=0.12,
    fixedsize="true",
)
c.edge("start", "RECEIVED")


def read_human_only(path: Path) -> set[tuple[str, str]]:
    """Chuyển chỉ con người làm được: giá trị trong ALLOWED_ACTORS không chứa tác nhân hệ thống."""
    human_sets = {"_HUM", "_DESK", "_FIELD", "_CMD"}
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "ALLOWED_ACTORS"
            and isinstance(node.value, ast.Dict)
        ):
            out = set()
            for k, v in zip(node.value.keys, node.value.values, strict=True):
                assert isinstance(k, ast.Tuple) and isinstance(v, ast.Name)
                if v.id in human_sets:
                    out.add((k.elts[0].attr, k.elts[1].attr))  # type: ignore[attr-defined]
                else:
                    assert v.id in {"_SYS", "_BOTH"}, v.id
            return out
    raise SystemExit("không tìm thấy ALLOWED_ACTORS")


HUMAN_EDGES = read_human_only(SM)
# cổng ra/vào để tách các cặp chuyển hai chiều
PORTS = {
    ("NORMALISED", "NEED_INFO"): ("ne", "nw"),
    ("NEED_INFO", "NORMALISED"): ("sw", "se"),
    ("TRIAGED", "PROPOSED"): ("w", "e"),
    ("PROPOSED", "TRIAGED"): ("se", "sw"),
    ("TRIAGED", "REVIEW"): ("e", "w"),
    ("REVIEW", "TRIAGED"): ("nw", "ne"),
    ("TRIAGED", "ESCALATED"): ("s", "n"),
    ("ESCALATED", "TRIAGED"): ("ne", "se"),
    ("ASSIGNED", "TRIAGED"): ("ne", "sw"),
    ("TRIAGED", "STALE"): ("se", "n"),
    ("STALE", "TRIAGED"): ("nw", ""),
    ("REJECTED", "TRIAGED"): ("w", ""),
}
for e in [*HUMAN_EDGES, *PORTS]:
    assert e in EDGES, e
# BLOCKED → TRIAGED đi vòng phía trên PROPOSED, không cắt qua nút này
c.waypoint("b1", CX[0], CY[2] - 27)
c.waypoint("b2", CX[2] - 20, CY[2] - 27)
c.edge("BLOCKED", "b1", tailport="n", arrowhead="none")
c.edge("b1", "b2", arrowhead="none")
c.edge("b2", "TRIAGED")
for a, b in EDGES:
    if (a, b) == ("BLOCKED", "TRIAGED"):
        continue
    attrs: dict[str, object] = {}
    if (a, b) in PORTS:
        tp, hp = PORTS[(a, b)]
        if tp:
            attrs["tailport"] = tp
        if hp:
            attrs["headport"] = hp
    if (a, b) in HUMAN_EDGES:
        attrs.update(color=HUMAN, penwidth=2)
    c.edge(a, b, **attrs)

# nhãn bất biến cạnh cạnh liên quan (vị trí đặt theo hình dựng thử, đơn vị điểm, gốc trên trái)
TAG = {"fontsize": 9.5, "fontcolor": HUMAN}
c.text("t_i2", 338, CY[1] - 9, "<B>I2</B>", html=True, **TAG)
c.text("t_i1a", CX[1] + 11, (CY[2] + CY[3]) / 2, "<B>I1</B>", html=True, **TAG)
c.text("t_i1b", 219, CY[3] - 9, "<B>I1</B>", html=True, **TAG)
c.text("t_i4", CX[2] - 11, (CY[2] + CY[3]) / 2, "<B>I4</B>", html=True, **TAG)
c.text("t_i3", 333, CY[2] - 20, "<B>duyệt</B>", html=True, **TAG)
c.text("t_i6", CX[3] + 11, (CY[2] + CY[3]) / 2, "<B>I6</B>", html=True, **TAG)
c.text("t_i5", 404, CY[4] - 30, "<B>I5</B>", html=True, fontsize=9.5, fontcolor="#333333")

# chú giải
ly = H - LEG + 12
c.line([(8, ly), (34, ly)], color=HUMAN, width=2)
c.text_left(
    "lg1",
    40,
    ly,
    "chỉ con người làm được (bảng ALLOWED_ACTORS, kiểm trong transition())",
    330,
    fontsize=9,
)
c.line([(8, ly + 14), (34, ly + 14)], color="#222222", width=0.9)
c.text_left(
    "lg2", 40, ly + 14, "hệ thống hoặc người làm được, vẫn qua transition() và ghi nhật ký", 300, fontsize=9
)

dot = c.build(splines="false", comment=__doc__ or "")
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
sys.stdout.write(dot)
