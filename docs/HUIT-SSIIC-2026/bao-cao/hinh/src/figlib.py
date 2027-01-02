"""Thư viện nhỏ dựng sơ đồ Graphviz có tọa độ cố định (neato -n2) cho báo cáo Vòng Loại.

Dùng cho các hình làn bơi và băng tầng: nền làn vẽ bằng lệnh xdot trong thuộc tính ``_background``
(không phải nút, nên không cản đường nối vuông góc), nút đặt theo tọa độ điểm (1/72 in), gốc ở góc
trên trái để dễ đọc; hàm ``build`` đổi sang hệ tọa độ của Graphviz (gốc dưới trái).

Quy ước màu theo dàn ý mục F: hệ thống #DCEBFA/#2F5D8A; người quyết định #FDE7C8/#B86E00;
điểm nghẽn hoặc chặn #C0392B; phần chưa cài đặt nét đứt xám #7F7F7F.
"""

from __future__ import annotations

import json
import subprocess

BSL = chr(92)
FONT = "Times New Roman,"  # dấu phẩy cuối: để Pango không hiểu "Roman" là kiểu chữ
BLUE_FILL, BLUE_LINE = "#DCEBFA", "#2F5D8A"
ORANGE_FILL, ORANGE_LINE = "#FDE7C8", "#B86E00"
RED = "#C0392B"
GREY = "#7F7F7F"
INK = "#222222"


def q(text: str) -> str:
    """Chuỗi trích dẫn cho thuộc tính dot."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def _xs(s: str) -> str:
    """Chuỗi xdot: độ dài tính theo byte UTF-8."""
    return f"{len(s.encode('utf-8'))} -{s}"


class Canvas:
    def __init__(self, width: float, height: float) -> None:
        self.w = width
        self.h = height
        self.bg: list[str] = []
        self.lines: list[str] = []
        self.icons: list[str] = []
        self.deferred: list[tuple[list[str], float, float, str, str, float]] = []

    # tọa độ: (x, y) tính từ góc trên trái
    def _p(self, x: float, y: float) -> str:
        return f"{x:.1f} {self.h - y:.1f}"

    def rect(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        fill: str,
        line: str = GREY,
        width: float = 0.8,
        dashed: bool = False,
    ) -> None:
        style = "dashed" if dashed else "solid"
        self.bg.append(
            f"S {_xs(style)} S {_xs(f'setlinewidth({width})')} c {_xs(line)} C {_xs(fill)} "
            f"P 4 {self._p(x0, y0)} {self._p(x1, y0)} {self._p(x1, y1)} {self._p(x0, y1)}"
        )

    def line(
        self, pts: list[tuple[float, float]], color: str = GREY, width: float = 0.8, dashed: bool = False
    ) -> None:
        style = "dashed" if dashed else "solid"
        coords = " ".join(self._p(x, y) for x, y in pts)
        self.bg.append(
            f"S {_xs(style)} S {_xs(f'setlinewidth({width})')} c {_xs(color)} L {len(pts)} {coords}"
        )

    def ledger_icon(self, x: float, y: float, s: float = 1.0) -> None:
        """Biểu tượng cuốn sổ nhỏ 'ghi nhật ký' (khoảng 9 × 11 pt), (x, y) là góc trên trái."""
        w, h = 9 * s, 11 * s
        self.rect(x, y, x + w, y + h, fill="#FFFFFF", line="#444444", width=0.8)
        self.rect(x, y, x + 2 * s, y + h, fill="#444444", line="#444444", width=0.5)
        for k in (3.2, 5.6, 8.0):
            self.line([(x + 3.6 * s, y + k * s), (x + w - 1.4 * s, y + k * s)], color="#444444", width=0.6)

    def node(self, name: str, x: float, y: float, label: str, *, html: bool = False, **attrs: object) -> None:
        lab = f"<{label}>" if html else q(label)
        extra = "".join(f", {k}={q(str(v))}" for k, v in attrs.items())
        self.lines.append(f'  {name} [pos="{x:.1f},{self.h - y:.1f}!", label={lab}{extra}];')

    def text(self, name: str, x: float, y: float, label: str, *, html: bool = False, **attrs: object) -> None:
        attrs.setdefault("shape", "plaintext")
        attrs.setdefault("style", "")
        attrs.setdefault("margin", "0")
        attrs.setdefault("width", "0")
        attrs.setdefault("height", "0")
        self.node(name, x, y, label, html=html, **attrs)

    def text_left(self, name: str, x: float, y: float, label: str, width: float, **attrs: object) -> None:
        """Dòng chữ căn trái bắt đầu ở x (ô cố định rộng ``width`` điểm, nhãn kết thúc bằng \\l)."""
        attrs.update(fixedsize="true", width=f"{width / 72:.3f}", height="0.2")
        self.text(name, x + width / 2, y, label, **attrs)
        self.lines[-1] = self.lines[-1].replace(q(label), q(label)[:-1] + BSL + 'l"')

    def waypoint(self, name: str, x: float, y: float) -> None:
        self.lines.append(
            f'  {name} [pos="{x:.1f},{self.h - y:.1f}!", shape=point, width=0.01, height=0.01, '
            f'style=invis, label=""];'
        )

    def edge(self, a: str, b: str, **attrs: object) -> None:
        extra = ", ".join(f"{k}={q(str(v))}" for k, v in attrs.items())
        self.lines.append(f"  {a} -> {b}" + (f" [{extra}]" if extra else "") + ";")

    def raw(self, s: str) -> None:
        self.lines.append(s)

    def icon_on(self, *names: str) -> None:
        """Gắn biểu tượng 'ghi nhật ký' vào góc trên phải của các nút (vị trí tính ở lượt dựng thử)."""
        self.icons.extend(names)

    def _node_boxes(self, dot: str) -> dict[str, tuple[float, float, float, float]]:
        """Lượt dựng thử: hộp bao (trái, trên, phải, dưới) của từng nút, gốc trên trái."""
        out = subprocess.run(
            ["dot", "-Kneato", "-n2", "-Tjson"], input=dot, capture_output=True, encoding="utf-8", check=True
        ).stdout
        boxes = {}
        for o in json.loads(out).get("objects", []):
            if "pos" not in o:
                continue
            x, y = (float(v) for v in o["pos"].split(","))
            w, h = float(o["width"]) * 72, float(o["height"]) * 72
            boxes[o["name"]] = (x - w / 2, self.h - y - h / 2, x + w / 2, self.h - y + h / 2)
        return boxes

    def actor(self, x: float, y: float, color: str = INK) -> None:
        """Hình người que kiểu UML, tâm thân tại (x, y), cao khoảng 30 điểm."""
        w = "setlinewidth(1.1)"
        self.bg.append(
            f"S {_xs('solid')} S {_xs(w)} c {_xs(color)} C {_xs('#FFFFFF')} E {self._p(x, y - 11)} 4.5 4.5"
        )
        self.line([(x, y - 6.5), (x, y + 6)], color=color, width=1.1)
        self.line([(x - 8, y - 2), (x + 8, y - 2)], color=color, width=1.1)
        self.line([(x - 7, y + 15), (x, y + 6), (x + 7, y + 15)], color=color, width=1.1)

    def arrow_head(self, x: float, y: float, color: str = INK, size: float = 5.0) -> None:
        """Đầu mũi tên tam giác chĩa xuống, mũi tại (x, y)."""
        self.bg.append(
            f"S {_xs('solid')} c {_xs(color)} C {_xs(color)} "
            f"P 3 {self._p(x, y)} {self._p(x - size * 0.6, y - size)} {self._p(x + size * 0.6, y - size)}"
        )

    def log_bus(
        self,
        names: list[str],
        bus_x: float,
        bottom: float,
        side: str = "right",
        color: str = GREY,
        dy: float = 0.0,
    ) -> None:
        """Đường gom 'ghi nhật ký': nhánh ngang từ cạnh mỗi nút tới trục dọc bus_x, rồi xuống tới ``bottom``."""
        self.deferred.append((names, bus_x, bottom, side, color, dy))

    def build(
        self, *, splines: str = "ortho", node_defaults: str = "", edge_defaults: str = "", comment: str = ""
    ) -> str:
        if self.icons or self.deferred:
            boxes = self._node_boxes(self._compose(splines, node_defaults, edge_defaults, comment))
            for name in self.icons:
                _, top, right, _ = boxes[name]
                self.ledger_icon(right - 3, top - 8)
            for names, bus_x, bottom, side, color, dy in self.deferred:
                ys = []
                for n in names:
                    left, top, right, low = boxes[n]
                    yc = (top + low) / 2 + dy
                    edge_x = right if side == "right" else left
                    self.line([(edge_x, yc), (bus_x, yc)], color=color, width=0.8, dashed=True)
                    ys.append(yc)
                self.line([(bus_x, min(ys)), (bus_x, bottom - 4)], color=color, width=0.8, dashed=True)
                self.arrow_head(bus_x, bottom, color=color)
            self.icons, self.deferred = [], []
        return self._compose(splines, node_defaults, edge_defaults, comment)

    def _compose(self, splines: str, node_defaults: str, edge_defaults: str, comment: str) -> str:
        bg = " ".join(self.bg)
        head = [f"// {line}" for line in comment.strip().splitlines()] + [
            "digraph G {",
            f'  graph [charset="UTF-8", fontname={q(FONT)}, bb="0,0,{self.w:.0f},{self.h:.0f}", pad=0.06,',
            f'         splines={splines}, outputorder=edgesfirst, bgcolor="white",',
            f"         _background={q(bg)}];",
            f'  node [fontname={q(FONT)}, fontsize=11, shape=box, style="rounded,filled", fillcolor="white",'
            f' color="{INK}", fontcolor="{INK}", penwidth=0.9, margin="0.06,0.03", height=0.3, width=0.3{node_defaults}];',
            f'  edge [fontname={q(FONT)}, fontsize=10, color="{INK}", penwidth=0.9, arrowsize=0.6{edge_defaults}];',
        ]
        return "\n".join(head + self.lines + ["}"]) + "\n"
