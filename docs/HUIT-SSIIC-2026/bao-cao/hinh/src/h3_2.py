"""Hình 3.2 — Ba đồ thị điều phối LangGraph (backend/src/cuunan/graph/pipelines.py, service/center.py).

(a) intake: START → extract → [interrupt_after] → fuse → triage → notify → END. extract (quy tắc + LLM) chạy
    ngoài khóa kho, không ghi gì; phần sau chạy dưới khóa theo thứ tự nhận tin (CommandCenter.ingest).
(b) review: START → ask (gọi interrupt()) → apply → END; apply_review bác bỏ hoặc chốt mức.
(c) dispatch: START → propose → route: có lệnh → await_approval (interrupt()) → apply → END; không có lệnh → END.
Cả ba compile với checkpointer SQLite trên máy trực; bộ nhớ khi kiểm thử; Postgres cho thí điểm (ADR-0005).
"""

from __future__ import annotations

import sys

from figlib import BLUE_FILL, BLUE_LINE, ORANGE_FILL, ORANGE_LINE, Canvas

W, H = 456, 326
PX1 = 366  # mép phải các khung đồ thị
c = Canvas(W, H)

SYS = {"fillcolor": BLUE_FILL, "color": BLUE_LINE}
HUM = {"fillcolor": ORANGE_FILL, "color": ORANGE_LINE, "penwidth": 1.3}
TERM = {
    "shape": "ellipse",
    "fontsize": 9.5,
    "style": "filled",
    "fillcolor": "#F2F2F2",
    "width": 0.47,
    "height": 0.27,
    "fixedsize": "true",
    "margin": "0.02,0.01",
}


def code(name: str) -> str:
    return f'<FONT FACE="Courier New"><B>{name}</B></FONT>'


def step(key: str, x: float, y: float, name: str, desc: str, style: dict[str, object]) -> None:
    c.node(key, x, y, f'{code(name)}<BR/><FONT POINT-SIZE="9.5">{desc}</FONT>', html=True, **style)


def panel(key: str, y0: float, y1: float, title: str) -> None:
    c.rect(0, y0, PX1, y1, fill="#F7F7F7", line="#B5B5B5", width=0.8)
    w = PX1 - 12
    c.text(
        f"t_{key}",
        6 + w / 2,
        y0 + 10,
        f'<TABLE BORDER="0" CELLPADDING="0" CELLSPACING="0"><TR><TD WIDTH="{w:.0f}" HEIGHT="15" FIXEDSIZE="TRUE" '
        f'ALIGN="LEFT">{title}</TD></TR></TABLE>',
        html=True,
        fontsize=10.5,
    )


# (a) intake
A0, A1, AY = 0, 104, 50
panel("a", A0, A1, f"<B>(a)</B> {code('intake')}: một luồng cho mỗi tin nhận được")
c.node("a_s", 20, AY, "START", **TERM)
step("a_ex", 80, AY, "extract", "trích xuất", SYS)
step("a_fu", 164, AY, "fuse", "gộp trùng", SYS)
step("a_tr", 226, AY, "triage", "xếp mức", SYS)
step("a_no", 294, AY, "notify", "báo tiếp nhận", SYS)
c.node("a_e", 350, AY, "END", **TERM)
for a, b in [("a_s", "a_ex"), ("a_ex", "a_fu"), ("a_fu", "a_tr"), ("a_tr", "a_no"), ("a_no", "a_e")]:
    c.edge(a, b)
# dấu dừng interrupt_after: hai vạch cam trên cạnh extract → fuse
for dx in (-2.5, 2.5):
    c.line([(124 + dx, AY - 10), (124 + dx, AY + 10)], color=ORANGE_LINE, width=2.2)
c.text(
    "a_mk",
    124,
    AY - 20,
    f'<FONT COLOR="{ORANGE_LINE}">{code("interrupt_after")}</FONT>',
    html=True,
    fontsize=9.5,
)
c.text_left(
    "a_n1",
    8,
    A1 - 25,
    "extract chạy ngoài khóa kho và không ghi gì; đồ thị dừng sau nó, phần còn lại chạy",
    350,
    fontsize=9.5,
    fontcolor="#333333",
)
c.text_left(
    "a_n2",
    8,
    A1 - 12,
    "tiếp dưới khóa kho theo đúng thứ tự nhận tin.",
    350,
    fontsize=9.5,
    fontcolor="#333333",
)

# (b) review
B0, B1 = 114, 178
BY = B0 + 40
panel("b", B0, B1, f"<B>(b)</B> {code('review')}: một luồng cho mỗi sự vụ cần người duyệt")
c.node("b_s", 20, BY, "START", **TERM)
step("b_ask", 118, BY, "ask", "<B>interrupt()</B>: chờ cán bộ trực duyệt", HUM)
step("b_ap", 260, BY, "apply", "bác bỏ, hoặc chốt mức ưu tiên", SYS)
c.node("b_e", 350, BY, "END", **TERM)
for a, b in [("b_s", "b_ask"), ("b_ask", "b_ap"), ("b_ap", "b_e")]:
    c.edge(a, b)

# (c) dispatch
C0, C1 = 188, 300
CY1, CY2 = C0 + 40, C0 + 88
panel("c", C0, C1, f"<B>(c)</B> {code('dispatch')}: một luồng cho mỗi lần đề xuất điều động")
c.node("c_s", 20, CY1, "START", **TERM)
step("c_pr", 100, CY1, "propose", "VROOM lập phương án", SYS)
c.node(
    "c_q",
    192,
    CY1,
    "có lệnh?",
    shape="diamond",
    fixedsize="true",
    width=0.78,
    height=0.5,
    fontsize=9.5,
    style="filled",
    fillcolor="white",
)
step("c_aw", 298, CY1, "await_approval", "<B>interrupt()</B>: chờ chỉ huy duyệt", HUM)
step("c_ap", 298, CY2, "apply", "giao đội cho lệnh được duyệt", SYS)
c.node("c_e", 192, CY2, "END", **TERM)
c.edge("c_s", "c_pr")
c.edge("c_pr", "c_q")
c.edge("c_q", "c_aw")
c.edge("c_aw", "c_ap")
c.edge("c_ap", "c_e")
c.edge("c_q", "c_e")
c.text("c_yes", 228, CY1 - 7, "có", fontsize=9.5)
c.text("c_no", 212, (CY1 + CY2) / 2 + 3, "không", fontsize=9.5)
c.text(
    "c_note",
    112,
    CY2,
    "không lệnh nào: lưu<BR/>phương án " + code("KHONG_CO_LENH"),
    html=True,
    fontsize=9.5,
    fontcolor="#555555",
)

# khối điểm khôi phục bên phải, nối chấm tới ba đồ thị
BX = 418
c.node(
    "ckpt",
    BX,
    150,
    '<B>Điểm khôi phục</B><BR/><FONT POINT-SIZE="9">(checkpointer)</FONT><BR/><BR/>'
    + '<FONT POINT-SIZE="9">'
    + code("SqliteSaver")
    + "</FONT><BR/>máy trực<BR/>↓<BR/>Postgres<BR/>cho thí điểm",
    html=True,
    shape="box",
    style="filled",
    fillcolor="#F2F2F2",
    color="#555555",
    width=1.05,
    height=1.75,
    fixedsize="true",
    fontsize=10,
)
for y_from, y_to in [((A0 + A1) / 2, 100), ((B0 + B1) / 2, 150), ((C0 + C1) / 2, 200)]:
    c.waypoint(f"wp_{int(y_from)}", PX1, y_from)
    c.waypoint(f"wq_{int(y_from)}", BX - 38, y_to)
    c.edge(
        f"wp_{int(y_from)}",
        f"wq_{int(y_from)}",
        style="dotted",
        arrowhead="none",
        color="#555555",
        penwidth=1.1,
    )

# chú giải
LY = H - 9
c.rect(4, LY - 6, 22, LY + 6, fill=ORANGE_FILL, line=ORANGE_LINE, width=1.2)
c.text_left(
    "lg1",
    28,
    LY,
    "nút gọi interrupt(): đồ thị dừng, lưu điểm khôi phục, chờ người bấm duyệt rồi chạy tiếp",
    420,
    fontsize=9.5,
)

dot = c.build(splines="false", comment=__doc__ or "")
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
sys.stdout.write(dot)
